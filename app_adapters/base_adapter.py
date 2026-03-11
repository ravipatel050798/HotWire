"""
HotWire - Base App Adapter (Universal — works everywhere)
Uses clipboard-based capture/injection as the universal fallback.
"""

import subprocess
from app_detector import AppInfo


class BaseAdapter:
    """
    Default adapter using clipboard-based text interaction.
    Works in 100% of macOS applications that support copy/paste.
    All other adapters inherit from this as their fallback.
    """

    def __init__(self, app_info: AppInfo):
        self.app_info = app_info

    @property
    def name(self) -> str:
        return "base"

    def get_context_hint(self) -> str:
        """Return a hint about the app context for the AI system prompt."""
        return f"The user is typing in {self.app_info.name}. Provide a plain text response."

    def format_response(self, response: str) -> str:
        """Format the AI response for this app. Base does minimal formatting."""
        # Strip markdown code fences for plain text apps
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue  # Skip the fence markers
            cleaned.append(line)

        return "\n".join(cleaned)
