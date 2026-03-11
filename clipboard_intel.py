"""
HotWire — Clipboard Intelligence 🧲
Silently watches your clipboard in the background.
When you copy something, it auto-detects what it is and provides smart analysis.

  Copy an error    → auto-suggests a fix
  Copy a URL       → auto-summarizes the page
  Copy code        → auto-reviews it
  Copy data/JSON   → auto-describes the structure

All analysis happens silently. Results are shown as a notification
and saved for your next "hey ai" query as extra context.
"""

import os
import sys
import re
import time
import threading
import hashlib
from typing import Optional, Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class ClipboardIntel:
    """
    Background clipboard watcher that silently analyzes copied content.
    """

    def __init__(self, on_insight: Callable[[str, str, str], None] = None):
        """
        Args:
            on_insight: Callback(content_type, content_preview, insight)
                        Called when analysis is ready.
        """
        self.on_insight = on_insight
        self._running = False
        self._thread = None
        self._last_hash = ""
        self._last_insight = ""  # Stored for next AI query context
        self._last_content_type = ""
        self._poll_interval = 2.0  # Check clipboard every 2 seconds

    @property
    def last_insight(self) -> str:
        """Get the last clipboard analysis result (for context injection)."""
        return self._last_insight

    @property
    def last_content_type(self) -> str:
        return self._last_content_type

    def start(self):
        """Start watching the clipboard in a background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        print("  🧲 Clipboard Intelligence: ON (watching in background)")

    def stop(self):
        """Stop watching."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    def _watch_loop(self):
        """Main loop — polls clipboard for changes."""
        import pyperclip

        while self._running:
            try:
                content = pyperclip.paste()
                if not content or len(content.strip()) < 5:
                    time.sleep(self._poll_interval)
                    continue

                # Hash to detect changes
                content_hash = hashlib.md5(content.encode()[:1000]).hexdigest()
                if content_hash == self._last_hash:
                    time.sleep(self._poll_interval)
                    continue

                self._last_hash = content_hash

                # Classify the content
                content_type = self._classify(content)
                if content_type == "unknown":
                    time.sleep(self._poll_interval)
                    continue

                self._last_content_type = content_type

                # Analyze in background
                threading.Thread(
                    target=self._analyze_async,
                    args=(content, content_type),
                    daemon=True
                ).start()

            except Exception:
                pass

            time.sleep(self._poll_interval)

    def _classify(self, content: str) -> str:
        """Classify clipboard content type."""
        content_stripped = content.strip()

        # Error / Stack trace
        if self._is_error(content_stripped):
            return "error"

        # URL
        if re.match(r'^https?://\S+$', content_stripped):
            return "url"

        # JSON
        if (content_stripped.startswith('{') and content_stripped.endswith('}')) or \
           (content_stripped.startswith('[') and content_stripped.endswith(']')):
            try:
                import json
                json.loads(content_stripped)
                return "json"
            except Exception:
                pass

        # Code (multi-line with code patterns)
        if self._is_code(content_stripped):
            return "code"

        # SQL
        if re.match(r'^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\s', content_stripped, re.I):
            return "sql"

        # Long text (articles, paragraphs)
        if len(content_stripped) > 200 and content_stripped.count('.') > 3:
            return "text"

        return "unknown"

    def _is_error(self, text: str) -> bool:
        """Detect if text is an error message or stack trace."""
        error_patterns = [
            r'Traceback \(most recent call last\)',
            r'Error:',
            r'Exception:',
            r'FATAL',
            r'at [\w.]+\([\w.]+:\d+\)',   # Java stack trace
            r'File ".*", line \d+',         # Python stack trace
            r'TypeError|ValueError|KeyError|AttributeError|ImportError',
            r'SyntaxError|IndentationError|NameError',
            r'npm ERR!',
            r'ENOENT|EACCES|EPERM',
            r'cannot find module',
            r'undefined is not',
            r'null pointer|segmentation fault|core dumped',
            r'BUILD FAILED|COMPILATION ERROR',
            r'^\s*\^+\s*$',  # Arrow pointing to error
            r'error\[\w+\]:',  # Rust errors
            r'panic:',  # Go panics
        ]
        return any(re.search(p, text, re.IGNORECASE | re.MULTILINE) for p in error_patterns)

    def _is_code(self, text: str) -> bool:
        """Detect if text is code."""
        code_patterns = [
            r'(def |class |import |from \w+ import)',  # Python
            r'(function |const |let |var |=>)',          # JavaScript
            r'(public |private |static |void )',         # Java/C#
            r'(fn |pub |impl |use |mod )',               # Rust
            r'(func |package |go\s)',                    # Go
            r'(#include|namespace |std::)',               # C/C++
            r'(<[a-z]+[\s>]|<\/[a-z]+>)',                # HTML
            r'(\{[\s\S]*\})',                             # Braces
        ]
        # Need multiple lines AND code patterns
        if text.count('\n') < 2:
            return False
        return any(re.search(p, text, re.MULTILINE) for p in code_patterns)

    def _analyze_async(self, content: str, content_type: str):
        """Run analysis in a background thread (sync wrapper for async)."""
        try:
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            insight = loop.run_until_complete(self._analyze(content, content_type))
            loop.close()

            if insight:
                self._last_insight = insight
                preview = content[:50].replace('\n', ' ')
                print(f"  🧲 Clipboard [{content_type}]: {preview}...")

                if self.on_insight:
                    self.on_insight(content_type, content[:100], insight)

        except Exception as e:
            print(f"  🧲 Clipboard analysis error: {e}")

    async def _analyze(self, content: str, content_type: str) -> str:
        """Analyze the clipboard content using AI."""
        import rich_notify

        # Truncate for API limits
        content_short = content[:3000]

        if content_type == "error":
            rich_notify.notify("HotWire", "🐛 Error detected in clipboard!", "warning")
            prompt = (
                "The user just copied this error/stack trace. Provide a concise fix:\n\n"
                f"```\n{content_short}\n```\n\n"
                "Reply with:\n1. What caused the error (1 line)\n2. How to fix it (code if applicable)\n3. Prevention tip"
            )

        elif content_type == "url":
            rich_notify.notify("HotWire", "🔗 URL copied — fetching summary...", "thinking")
            # Try to fetch the URL content
            try:
                import urllib.request
                req = urllib.request.Request(content.strip(), headers={'User-Agent': 'HotWire/1.0'})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    html = resp.read().decode('utf-8', errors='replace')[:5000]
                # Strip HTML tags for a rough text extraction
                text = re.sub(r'<[^>]+>', ' ', html)
                text = re.sub(r'\s+', ' ', text).strip()[:2000]
                prompt = f"Summarize this web page in 3 bullet points:\n\nURL: {content.strip()}\n\nContent:\n{text}"
            except Exception:
                prompt = f"The user copied this URL: {content.strip()}\nWhat is this likely about? Provide context."

        elif content_type == "code":
            rich_notify.notify("HotWire", "💻 Code copied — reviewing...", "thinking")
            prompt = (
                "The user just copied this code. Give a quick review:\n\n"
                f"```\n{content_short}\n```\n\n"
                "Reply with:\n1. What the code does (1 line)\n2. Any bugs or issues\n3. One improvement suggestion"
            )

        elif content_type == "json":
            rich_notify.notify("HotWire", "📋 JSON copied — analyzing structure...", "thinking")
            prompt = (
                "The user copied this JSON data. Describe its structure:\n\n"
                f"```json\n{content_short}\n```\n\n"
                "Reply with: structure overview, key fields, and data type."
            )

        elif content_type == "sql":
            rich_notify.notify("HotWire", "🗃️ SQL copied — analyzing query...", "thinking")
            prompt = (
                "The user copied this SQL query. Review it:\n\n"
                f"```sql\n{content_short}\n```\n\n"
                "Reply with:\n1. What the query does\n2. Any issues or optimizations\n3. Performance tips"
            )

        elif content_type == "text":
            rich_notify.notify("HotWire", "📝 Text copied — summarizing...", "thinking")
            prompt = f"Summarize this text in 3 concise bullet points:\n\n{content_short}"

        else:
            return ""

        # Send to AI
        try:
            from ai_router import route_to_ai
            result = await route_to_ai("default", prompt)
            if result:
                rich_notify.notify("HotWire", f"🧲 Clipboard insight ready!", "success")
            return result or ""
        except Exception as e:
            return f"Analysis error: {str(e)[:100]}"
