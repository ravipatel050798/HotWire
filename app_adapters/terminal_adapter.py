"""
HotWire - Terminal Adapter
Special handling for Terminal, iTerm2, and Warp.
"""

from .base_adapter import BaseAdapter


class TerminalAdapter(BaseAdapter):
    """Adapter for terminal applications."""

    @property
    def name(self) -> str:
        return "terminal"

    def get_context_hint(self) -> str:
        return (
            f"The user is working in a terminal ({self.app_info.name}). "
            "If they ask for commands, provide the exact shell commands ready to paste. "
            "If they ask for code, provide complete working code. "
            "If they ask for scripts, provide complete executable scripts. "
            "Do NOT wrap commands in markdown code fences — return raw commands only."
        )

    def format_response(self, response: str) -> str:
        """Format for terminal: strip all markdown, raw text only."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code_block = not in_code_block
                continue
            # Remove markdown formatting
            if stripped.startswith("# "):
                cleaned.append(stripped[2:])
            elif stripped.startswith("## "):
                cleaned.append(stripped[3:])
            elif stripped.startswith("### "):
                cleaned.append(stripped[4:])
            elif stripped.startswith("**") and stripped.endswith("**"):
                cleaned.append(stripped[2:-2])
            else:
                cleaned.append(line)

        return "\n".join(cleaned)
