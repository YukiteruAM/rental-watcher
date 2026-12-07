import argparse
import logging
import signal
import threading
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from .config import load_config
from .filters import Filters
from .health import HealthState, serve
from .http_client import BlockedError, HttpClient
from .notifier import TelegramNotifier
from .sources import build_sources
from .storage import Storage

log = logging.getLogger("watcher")


class App:
    def __init__(self, cfg: dict):
        env = cfg["env"]
        self.cfg = cfg
        self.store = Storage(env["db_path"])
        self.http = HttpClient(cfg["http"], env["user_agent"])
        self.sources = build_sources(cfg, self.http)
        self.filters = Filters(cfg["filters"])
        n = cfg["notify"]
        self.notifier = TelegramNotifier(env["token"], env["chat_id"], n.get("send_interval", 1.1))
        self.max_per_cycle = n.get("max_per_cycle", 10)
        self.first_silent = n.get("first_run_silent", True)
        interval = min(max(cfg["schedule"].get("interval_minutes", 7), 5), 10)
        self.interval = interval
        self.health = HealthState(max_age=interval * 60 * 3)
        self.lock = threading.Lock()

    def collect(self) -> None:
        for src in self.sources:
            try:
                items = src.fetch()
            except BlockedError as e:
                log.error("[%s] blocked: %s (адаптер пропущен, обход не выполняется)", src.name, e)
                self.health.source_error(src.name)
                continue
            except Exception:
                log.exception("[%s] fetch failed", src.name)
                self.health.source_error(src.name)
                continue
            self.health.source_ok(src.name)
            silent = self.first_silent and self.store.count_source(src.name) == 0
            new = 0
            for it in items:
                ok, why = self.filters.matches(it)
                if self.store.add(it, matched=ok, notified=silent or not ok):
                    new += 1
                    log.debug("[%s] %s matched=%s (%s)", src.name, it.url, ok, why)
            log.info("[%s] fetched=%d new=%d silent=%s", src.name, len(items), new, silent)

    def notify(self) -> None:
        pending = self.store.pending()
        head, rest = pending[: self.max_per_cycle], pending[self.max_per_cycle:]
        sent = []
        for rid, l in head:
            if not self.notifier.send_listing(l):
                break
            sent.append(rid)
        self.store.mark_notified(sent)
        if rest and len(sent) == len(head):
            ok = self.notifier.send_text(f"…и ещё {len(rest)} новых объявлений (показаны первые {len(head)}).")
            if ok:
                self.store.mark_notified([rid for rid, _ in rest])

    def cycle(self) -> None:
        if not self.lock.acquire(blocking=False):
            return
        try:
            self.collect()
            self.notify()
            self.health.cycle_done()
        except Exception:
            log.exception("cycle failed")
        finally:
            self.lock.release()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="один проход и выход (для GitHub Actions/cron)")
    args = ap.parse_args()

    cfg = load_config()
    logging.basicConfig(level=cfg["env"]["log_level"],
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = App(cfg)
    if not app.sources:
        log.warning("Нет включённых источников: включите хотя бы один в config.yaml")

    if args.once:
        app.cycle()
        return

    serve(app.health, cfg["env"]["health_port"])
    sched = BackgroundScheduler()
    sched.add_job(app.cycle, "interval", minutes=app.interval,
                  jitter=cfg["schedule"].get("jitter_seconds", 30),
                  max_instances=1, coalesce=True, next_run_time=datetime.now())
    sched.start()
    log.info("started: %d sources, every %d min", len(app.sources), app.interval)
    stop = threading.Event()
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, lambda *_: stop.set())
    stop.wait()
    sched.shutdown(wait=False)


if __name__ == "__main__":
    main()
