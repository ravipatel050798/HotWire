"""
HotWire - Browser Adapter
Handles Safari, Chrome, Firefox, Arc, etc.
"""

from .base_adapter import BaseAdapter


class BrowserAdapter(BaseAdapter):
    """Adapter for web browsers."""

    @property
    def name(self) -> str:
        return "browser"

    def get_context_hint(self) -> str:
        return (
            f"The user is typing in a web browser ({self.app_info.name}). "
            "They may be typing in a text field, search box, email compose, "
            "chat application, or content management system. "
            "Provide the response in the format most appropriate for the content requested. "
            "If code is requested, provide complete code without markdown fences."
        )

    def format_response(self, response: str) -> str:
        """Format for browser text fields — strip markdown fences."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            cleaned.append(line)

        return "\n".join(cleaned)
