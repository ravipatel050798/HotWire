"""
HotWire - Response Formatter
Formats AI responses based on content type and target application.
Handles code, formulas, tables, prose, and more.
"""

import re
from typing import Optional
from app_detector import AppInfo


class ResponseFormatter:
    """
    Formats AI responses for the target application.
    Strips/adds markdown formatting as appropriate.
    """

    def __init__(self, app_info: AppInfo):
        self.app_info = app_info

    def format(self, response: str) -> str:
        """
        Format the AI response for the target app.
        Detects the content type and applies appropriate formatting.
        """
        if not response:
            return ""

        # Get the adapter for formatting
        from app_detector import get_adapter_for_app
        adapter = get_adapter_for_app(self.app_info)

        # Use the adapter's format_response method
        formatted = adapter.format_response(response)

        # Clean up excessive whitespace
        formatted = self._clean_whitespace(formatted)

        return formatted

    def get_system_prompt_hint(self) -> str:
        """Get a system prompt hint based on the target app for better AI responses."""
        from app_detector import get_adapter_for_app
        adapter = get_adapter_for_app(self.app_info)
        return adapter.get_context_hint()

    def _clean_whitespace(self, text: str) -> str:
        """Clean up excessive blank lines while preserving code structure."""
        lines = text.split("\n")
        cleaned = []
        prev_blank = False

        for line in lines:
            is_blank = not line.strip()
            if is_blank and prev_blank:
                continue  # Skip consecutive blank lines
            cleaned.append(line)
            prev_blank = is_blank

        # Remove leading/trailing blank lines
        result = "\n".join(cleaned).strip()
        return result

    @staticmethod
    def detect_content_type(response: str) -> str:
        """
        Detect the type of content in the AI response.
        Returns: 'code', 'formula', 'table', 'list', 'prose'
        """
        lines = response.strip().split("\n")
        code_fence_count = sum(1 for l in lines if l.strip().startswith("```"))
        
        # Code block detection
        if code_fence_count >= 2:
            return "code"

        # Formula detection (Excel/Sheets style)
        if any(l.strip().startswith("=") for l in lines):
            return "formula"

        # Table detection (markdown tables or TSV)
        table_lines = [l for l in lines if "|" in l or "\t" in l]
        if len(table_lines) > 2:
            return "table"

        # List detection
        list_lines = [l for l in lines if re.match(r"^\s*[-*•]\s", l) or re.match(r"^\s*\d+\.\s", l)]
        if len(list_lines) > len(lines) * 0.5:
            return "list"

        return "prose"
