"""SQLite queue for spends when Google Sheets is unavailable."""
import sqlite3
import uuid
import json
from datetime import datetime
from dataclasses import asdict
from bot.models import Spend


class LocalQueue:
    def __init__(self, db_path: str = "spend_queue.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS pending_spends (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    done INTEGER DEFAULT 0
                )
            """)

    def enqueue(self, spend: Spend):
        data = asdict(spend)
        data["timestamp"] = spend.timestamp.isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO pending_spends (id, data, created_at) VALUES (?, ?, ?)",
                (str(uuid.uuid4()), json.dumps(data), datetime.now().isoformat()),
            )

    def fetch_pending(self):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, data FROM pending_spends WHERE done = 0 ORDER BY created_at"
            ).fetchall()
        result = []
        for row_id, data in rows:
            parsed = json.loads(data)
            parsed["timestamp"] = datetime.fromisoformat(parsed["timestamp"])
            s = Spend(**parsed)
            s.id = row_id
            result.append(s)
        return result

    def mark_done(self, spend_id: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE pending_spends SET done = 1 WHERE id = ?", (spend_id,))