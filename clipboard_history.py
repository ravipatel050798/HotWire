"""
HotWire - Smart Clipboard History
Ring buffer of last 20 clipboard items with AI query support.
"hey ai, compare my last 2 clips"
"hey ai, summarize my clipboard history"
"""

import time
import threading
import pyperclip
from typing import List, Optional
from collections import deque


class ClipboardHistory:
    """
    Lightweight clipboard monitor that keeps the last 20 unique items.
    Runs a background thread polling every 2 seconds.
    """

    def __init__(self, max_items: int = 20, poll_interval: float = 2.0):
        self.max_items = max_items
        self.poll_interval = poll_interval
        self._history: deque = deque(maxlen=max_items)
        self._last_content = ""
        self._running = False
        self._thread = None

    def start(self):
        """Start monitoring clipboard in background."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop monitoring."""
        self._running = False

    def _monitor_loop(self):
        """Background loop that checks clipboard for changes."""
        while self._running:
            try:
                current = pyperclip.paste()
                if current and current != self._last_content and current.strip():
                    self._last_content = current
                    self._history.append({
                        "content": current[:2000],  # Cap length
                        "timestamp": time.time(),
                    })
            except Exception:
                pass
            time.sleep(self.poll_interval)

    def get_last_n(self, n: int = 5) -> List[dict]:
        """Get the last N clipboard items (most recent first)."""
        items = list(self._history)
        return list(reversed(items[-n:]))

    def get_item(self, index: int) -> Optional[str]:
        """Get a specific item by index (0 = most recent)."""
        items = list(self._history)
        if 0 <= index < len(items):
            return items[-(index + 1)]["content"]
        return None

    def compare_last_n(self, n: int = 2) -> str:
        """Compare the last N clipboard items for AI context."""
        items = self.get_last_n(n)
        if len(items) < 2:
            return "Not enough clipboard items to compare."

        parts = [f"Compare these {len(items)} clipboard items:\n"]
        for i, item in enumerate(items, 1):
            content = item["content"][:500]
            parts.append(f"--- Clip {i} ---\n{content}\n")

        return "\n".join(parts)

    def summarize_history(self) -> str:
        """Create a summary of all clipboard history for AI context."""
        items = self.get_last_n(self.max_items)
        if not items:
            return "Clipboard history is empty."

        parts = [f"Clipboard history ({len(items)} items, most recent first):\n"]
        for i, item in enumerate(items, 1):
            content = item["content"][:100].replace("\n", " ")
            parts.append(f"{i}. {content}...")

        return "\n".join(parts)

    @property
    def count(self) -> int:
        return len(self._history)
