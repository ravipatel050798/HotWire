"""
HotWire - Microsoft Office Adapter
Smart interaction with Word, Excel, and PowerPoint via AppleScript.
"""

from .base_adapter import BaseAdapter
from app_detector import AppInfo


class OfficeAdapter(BaseAdapter):
    """Adapter for Microsoft Office apps (Word, Excel, PowerPoint)."""

    @property
    def name(self) -> str:
        return "office"

    def get_context_hint(self) -> str:
        if self.app_info.is_spreadsheet:
            return (
                f"The user is working in {self.app_info.name} (spreadsheet). "
                "If they ask for formulas, return Excel-compatible formulas like =VLOOKUP(...). "
                "If they ask for data, return tab-separated values. "
                "If they ask for code (VBA macros), provide complete VBA code."
            )
        elif self.app_info.is_presentation:
            return (
                f"The user is working in {self.app_info.name} (presentation). "
                "Format responses as concise bullet points suitable for slides. "
                "If asked for speaker notes, provide detailed notes."
            )
        else:
            return (
                f"The user is working in {self.app_info.name} (document editor). "
                "Provide well-formatted text responses. If asked for code, provide complete code."
            )

    def format_response(self, response: str) -> str:
        """Format response for Office apps."""
        if self.app_info.is_spreadsheet:
            return self._format_for_spreadsheet(response)
        elif self.app_info.is_presentation:
            return self._format_for_presentation(response)
        else:
            return self._format_for_word(response)

    def _format_for_spreadsheet(self, response: str) -> str:
        """Format for Excel: strip markdown, keep formulas and TSV data."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code_block = not in_code_block
                continue
            # Keep formula lines as-is
            if stripped.startswith("="):
                cleaned.append(stripped)
            elif in_code_block:
                cleaned.append(line)
            else:
                cleaned.append(line)

        return "\n".join(cleaned)

    def _format_for_presentation(self, response: str) -> str:
        """Format for PowerPoint: bullet points, concise."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            if in_code_block:
                cleaned.append(line)
            else:
                # Convert markdown bullets to plain bullets
                stripped = line.strip()
                if stripped.startswith("- "):
                    cleaned.append("• " + stripped[2:])
                elif stripped.startswith("* "):
                    cleaned.append("• " + stripped[2:])
                else:
                    cleaned.append(line)

        return "\n".join(cleaned)

    def _format_for_word(self, response: str) -> str:
        """Format for Word: clean markdown for rich text paste."""
        lines = response.split("\n")
        cleaned = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            cleaned.append(line)

        return "\n".join(cleaned)
