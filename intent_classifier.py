"""
HotWire - Intent Classifier
Determines if a prompt is a Q&A request or a local system task.
"""

import re
from typing import Tuple, Optional, Dict, Any


# Keywords that indicate local task intent
LOCAL_TASK_KEYWORDS = {
    # File operations
    "move": "file_move",
    "copy": "file_copy",
    "delete": "file_delete",
    "remove": "file_delete",
    "rename": "file_rename",
    "find file": "file_search",
    "search file": "file_search",
    "find all": "file_search",
    "search for": "file_search",
    "organize": "file_organize",
    "sort files": "file_organize",
    "create folder": "folder_create",
    "make folder": "folder_create",
    "create directory": "folder_create",
    "make directory": "folder_create",
    "new folder": "folder_create",
    "how big": "file_info",
    "file size": "file_info",
    "folder size": "file_info",
    "disk space": "file_info",
    "largest files": "file_info",
    "list files": "file_list",

    # App operations
    "open app": "app_open",
    "launch": "app_open",
    "close app": "app_close",
    "quit app": "app_close",
    "open ": "app_open",  # Broad match, checked last

    # System operations
    "empty trash": "shell_command",
    "empty the trash": "shell_command",
    "show processes": "shell_command",
    "running processes": "shell_command",
    "disk usage": "shell_command",
    "system info": "shell_command",
    "battery": "shell_command",
    "screenshot": "shell_command",
    "wifi": "shell_command",
    "ip address": "shell_command",
}

# Patterns that STRONGLY indicate Q&A (not local task)
QA_INDICATORS = [
    r"(?:what|who|when|where|why|how)\s+(?:is|are|was|were|do|does|did|can|could|would|should)",
    r"explain\b", r"summarize\b", r"translate\b", r"write\s+(?:a|an|me|the)\b",
    r"give\s+me\s+(?:a|an|the)\b", r"tell\s+me\s+about\b",
    r"(?:fix|check|review)\s+(?:the|this|my)\s+(?:grammar|spelling|code|writing|text)",
    r"(?:create|write|generate)\s+(?:a|an|the)\s+(?:code|script|function|class|program|email|letter|essay|poem|story)",
    r"(?:convert|transform|parse)\s+(?:this|the|my)",
    r"(?:code|program|script|function|algorithm)\s+(?:for|to|that|which)",
    r"(?:formula|equation)\s+(?:for|to)",
    r"(?:what|how)\s+(?:does|do)\s+",
    r"(?:difference|compare)\s+between",
    r"(?:pros?\s+and\s+cons?)",
    r"(?:example|sample)\s+(?:of|for)",
]


class IntentResult:
    """Result of intent classification."""

    def __init__(self, intent_type: str, action: str = "", params: Dict[str, Any] = None):
        self.intent_type = intent_type  # 'qa' or 'local_task'
        self.action = action            # e.g., 'file_move', 'app_open'
        self.params = params or {}

    @property
    def is_qa(self) -> bool:
        return self.intent_type == "qa"

    @property
    def is_local_task(self) -> bool:
        return self.intent_type == "local_task"

    def __repr__(self):
        return f"IntentResult(type='{self.intent_type}', action='{self.action}', params={self.params})"


def classify_intent(prompt: str) -> IntentResult:
    """
    Classify whether a prompt is a Q&A request or a local system task.
    
    Args:
        prompt: The clean prompt (trigger word already removed)
        
    Returns:
        IntentResult with intent_type, action, and params
    """
    if not prompt or not prompt.strip():
        return IntentResult("qa")

    text = prompt.strip().lower()

    # Check for strong Q&A indicators first
    for pattern in QA_INDICATORS:
        if re.search(pattern, text, re.IGNORECASE):
            return IntentResult("qa")

    # Check for local task keywords
    for keyword, action in LOCAL_TASK_KEYWORDS.items():
        if keyword in text:
            params = _extract_task_params(text, action)
            return IntentResult("local_task", action=action, params=params)

    # Default to Q&A for ambiguous cases
    return IntentResult("qa")


def _extract_task_params(text: str, action: str) -> Dict[str, Any]:
    """Extract parameters from the prompt for local task execution."""
    params = {"raw_prompt": text}

    if action.startswith("file_"):
        # Try to extract file paths, patterns, and locations
        # Look for common path patterns
        path_pattern = r"(?:from|in|at|to)\s+([~/][\w/.\-\s]+|(?:Desktop|Documents|Downloads|Pictures|Music|Movies|Home)(?:/[\w/.\-\s]*)?)"
        paths = re.findall(path_pattern, text, re.IGNORECASE)

        if len(paths) >= 2:
            params["source"] = paths[0].strip()
            params["destination"] = paths[1].strip()
        elif len(paths) == 1:
            params["path"] = paths[0].strip()

        # Look for file type patterns
        ext_pattern = r"\.(\w{1,5})\b"
        extensions = re.findall(ext_pattern, text)
        if extensions:
            params["extensions"] = extensions

        # Look for "all" keyword
        if "all " in text:
            params["all_matching"] = True

    elif action == "app_open":
        # Extract app name
        match = re.search(r"(?:open|launch)\s+(.+?)(?:\s*$|\s+(?:app|application))", text, re.IGNORECASE)
        if match:
            params["app_name"] = match.group(1).strip()

    elif action == "app_close":
        match = re.search(r"(?:close|quit)\s+(.+?)(?:\s*$|\s+(?:app|application))", text, re.IGNORECASE)
        if match:
            params["app_name"] = match.group(1).strip()

    return params
