import html
import logging
import time

import httpx

from .models import Listing

log = logging.getLogger(__name__)


def format_message(l: Listing) -> str:
    e = html.escape
    lines = [f"🏠 <b>{e(l.title)}</b>"]
    if l.price is not None:
        lines.append(f"💰 {l.price:,} {l.currency}".replace(",", " "))
    meta = []
    if l.rooms is not None:
        meta.append("студия" if l.rooms == 0 else f"{l.rooms}-комн.")
    if l.area:
        meta.append(f"{l.area:g} м²")
    if meta:
        lines.append("🛏 " + " · ".join(meta))
    if l.address or l.district:
        lines.append("📍 " + e(l.address or l.district))
    lines.append(f"🔗 {e(l.url)}")
    lines.append(f"<i>{e(l.source)}</i>")
    return "\n".join(lines)


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str, interval: float = 1.1):
        self.token, self.chat_id, self.interval = token, chat_id, interval
        self.dry_run = not (token and chat_id)
        if self.dry_run:
            log.warning("TELEGRAM_BOT_TOKEN/CHAT_ID не заданы: режим dry-run (только лог)")
        self.client = httpx.Client(timeout=15)

    def send_text(self, text: str) -> bool:
        if self.dry_run:
            log.info("DRY-RUN message:\n%s", text)
            return True
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML"}
        for _ in range(3):
            try:
                r = self.client.post(url, json=payload)
            except httpx.HTTPError as e:
                log.error("telegram error: %s", e)
                time.sleep(2)
                continue
            if r.status_code == 200:
                time.sleep(self.interval)
                return True
            if r.status_code == 429:
                wait = r.json().get("parameters", {}).get("retry_after", 5)
                time.sleep(wait + 1)
                continue
            log.error("telegram %s: %s", r.status_code, r.text[:200])
            return False
        return False

    def send_listing(self, l: Listing) -> bool:
        return self.send_text(format_message(l))
