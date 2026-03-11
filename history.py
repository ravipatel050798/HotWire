"""
HotWire - History Module
SQLite-based log of all queries and operations.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from config import CONFIG_DIR, HISTORY_DB


class History:
    """Stores and retrieves query/operation history."""

    def __init__(self, db_path: Path = None):
        self.db_path = db_path or HISTORY_DB
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                intent_type TEXT NOT NULL,
                provider TEXT,
                prompt TEXT NOT NULL,
                response TEXT,
                app_name TEXT,
                action TEXT,
                status TEXT DEFAULT 'success'
            )
        """)
        conn.commit()
        conn.close()

    def add_entry(self, intent_type: str, prompt: str, response: str = "",
                  provider: str = "", app_name: str = "", action: str = "",
                  status: str = "success"):
        """Add a new history entry."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            conn.execute(
                """INSERT INTO history 
                   (timestamp, intent_type, provider, prompt, response, app_name, action, status) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    datetime.now().isoformat(),
                    intent_type,
                    provider,
                    prompt[:500],  # Truncate long prompts
                    response[:2000],  # Truncate long responses
                    app_name,
                    action,
                    status,
                )
            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ History write error: {e}")

    def get_recent(self, count: int = 10) -> List[Dict[str, Any]]:
        """Get the most recent history entries."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM history ORDER BY id DESC LIMIT ?", (count,)
            )
            entries = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return entries
        except Exception:
            return []

    def get_count(self) -> int:
        """Get total number of history entries."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.execute("SELECT COUNT(*) FROM history")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception:
            return 0

    def clear(self):
        """Clear all history."""
        try:
            conn = sqlite3.connect(str(self.db_path))
            conn.execute("DELETE FROM history")
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ History clear error: {e}")

    def format_recent(self, count: int = 10) -> str:
        """Format recent history for display."""
        entries = self.get_recent(count)
        if not entries:
            return "No history yet."

        lines = []
        for entry in entries:
            ts = entry["timestamp"][:16].replace("T", " ")
            provider = entry.get("provider", "")
            prompt = entry["prompt"][:60]
            icon = "🤖" if entry["intent_type"] == "qa" else "⚙️"
            lines.append(f"{icon} [{ts}] {provider}: {prompt}...")

        return "\n".join(lines)
