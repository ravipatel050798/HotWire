"""
HotWire - Email Adapter
Smart interaction with email apps: Gmail (browser), Outlook, Apple Mail.
Formats AI responses as professional emails with greeting, body, and sign-off.
"""

from .base_adapter import BaseAdapter
from app_detector import AppInfo


class EmailAdapter(BaseAdapter):
    """Adapter for email applications."""

    @property
    def name(self) -> str:
        return "email"

    def get_context_hint(self) -> str:
        return (
            f"The user is composing an email in {self.app_info.name}. "
            "Format your response as a complete, professional email. "
            "Include:\n"
            "- An appropriate greeting (e.g., 'Hi [Name],' or 'Dear Team,')\n"
            "- Well-structured body paragraphs\n"
            "- A professional sign-off (e.g., 'Best regards,' or 'Thanks,')\n"
            "- Leave [Name] or [Recipient] as placeholders if the name isn't specified\n"
            "Do NOT include a subject line unless explicitly asked. "
            "Do NOT use markdown formatting — return plain text suitable for email. "
            "Match the tone to the request: formal for business, casual for team/friends."
        )

    def format_response(self, response: str) -> str:
        """Format for email — clean plain text, no markdown."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code_block = not in_code_block
                continue
            # Remove markdown bold/italic
            if not in_code_block:
                line = line.replace("**", "").replace("__", "")
                line = line.replace("*", "").replace("_", "")
                # Convert markdown bullets to plain dashes
                if stripped.startswith("- "):
                    line = line.replace("- ", "• ", 1)
                elif stripped.startswith("* "):
                    line = line.replace("* ", "• ", 1)
                # Remove markdown headers
                if stripped.startswith("# "):
                    line = stripped[2:]
                elif stripped.startswith("## "):
                    line = stripped[3:]
                elif stripped.startswith("### "):
                    line = stripped[4:]
            cleaned.append(line)

        return "\n".join(cleaned)
