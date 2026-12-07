import json
import sqlite3
import threading
from datetime import datetime, timezone

from .models import Listing

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source TEXT NOT NULL,
  external_id TEXT NOT NULL,
  url TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  data TEXT NOT NULL,
  matched INTEGER NOT NULL,
  notified INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(source, external_id)
);
CREATE INDEX IF NOT EXISTS idx_url ON listings(url);
CREATE INDEX IF NOT EXISTS idx_hash ON listings(content_hash);
"""


class Storage:
    def __init__(self, path: str):
        if path != ":memory:":
            import os
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript(SCHEMA)

    def count_source(self, source: str) -> int:
        with self.lock:
            return self.db.execute("SELECT COUNT(*) FROM listings WHERE source=?", (source,)).fetchone()[0]

    def exists(self, l: Listing) -> bool:
        with self.lock:
            return self.db.execute(
                "SELECT 1 FROM listings WHERE (source=? AND external_id=?) OR url=? OR content_hash=? LIMIT 1",
                (l.source, l.external_id, l.url, l.content_hash)).fetchone() is not None

    def add(self, l: Listing, matched: bool, notified: bool) -> bool:
        """True, если объявление новое и сохранено."""
        if self.exists(l):
            return False
        with self.lock:
            try:
                self.db.execute(
                    "INSERT INTO listings(source,external_id,url,content_hash,data,matched,notified,created_at)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    (l.source, l.external_id, l.url, l.content_hash,
                     json.dumps(l.to_dict(), ensure_ascii=False),
                     int(matched), int(notified), datetime.now(timezone.utc).isoformat()))
                self.db.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    def pending(self, limit: int = 200) -> list[tuple[int, Listing]]:
        with self.lock:
            rows = self.db.execute(
                "SELECT id,data FROM listings WHERE matched=1 AND notified=0 ORDER BY id LIMIT ?",
                (limit,)).fetchall()
        return [(i, Listing(**json.loads(d))) for i, d in rows]

    def mark_notified(self, ids: list[int]) -> None:
        if not ids:
            return
        with self.lock:
            self.db.executemany("UPDATE listings SET notified=1 WHERE id=?", [(i,) for i in ids])
            self.db.commit()
