"""
HotWire - Apple iWork Adapter
Smart interaction with Pages, Numbers, and Keynote.
"""

from .base_adapter import BaseAdapter


class IWorkAdapter(BaseAdapter):
    """Adapter for Apple iWork apps (Pages, Numbers, Keynote)."""

    @property
    def name(self) -> str:
        return "iwork"

    def get_context_hint(self) -> str:
        if self.app_info.is_spreadsheet:
            return (
                f"The user is working in {self.app_info.name} (Apple spreadsheet). "
                "Provide formulas compatible with Numbers. Return data as tab-separated values."
            )
        elif self.app_info.is_presentation:
            return (
                f"The user is working in {self.app_info.name} (Apple presentation). "
                "Format responses as concise bullet points for slides."
            )
        return (
            f"The user is working in {self.app_info.name} (Apple document editor). "
            "Provide well-formatted text."
        )

    def format_response(self, response: str) -> str:
        """Format for iWork — similar to Office but Apple-compatible."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            if not in_code_block:
                stripped = line.strip()
                if stripped.startswith("- "):
                    cleaned.append("• " + stripped[2:])
                elif stripped.startswith("* "):
                    cleaned.append("• " + stripped[2:])
                else:
                    cleaned.append(line)
            else:
                cleaned.append(line)

        return "\n".join(cleaned)
