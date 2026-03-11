"""
HotWire — Auto-Debug Detective 🐛
Automatically detects errors/stack traces in typed or pasted content
and proactively suggests fixes WITHOUT being asked.

When the user types/pastes something that looks like an error:
  1. HotWire silently detects it's an error
  2. Searches for a fix via AI
  3. Shows the fix as a notification
  4. Caches the fix for the next "hey ai" query
"""

import re
from typing import Optional, Tuple


# Error indicators ranked by confidence
ERROR_PATTERNS = [
    # Python
    (r'Traceback \(most recent call last\)', "python", 0.99),
    (r'File ".*", line \d+', "python", 0.90),
    (r'(TypeError|ValueError|KeyError|AttributeError|ImportError|NameError|IndexError|RuntimeError)\b', "python", 0.85),
    (r'SyntaxError|IndentationError|TabError', "python", 0.95),
    (r'ModuleNotFoundError', "python", 0.95),

    # JavaScript / Node
    (r'(ReferenceError|TypeError|SyntaxError|RangeError):', "javascript", 0.85),
    (r'at [\w.]+\s*\(.*:\d+:\d+\)', "javascript", 0.90),
    (r'npm ERR!', "javascript", 0.95),
    (r'Cannot find module', "javascript", 0.90),
    (r'undefined is not (a function|an object)', "javascript", 0.85),
    (r'Uncaught (Error|TypeError|SyntaxError)', "javascript", 0.90),

    # Java / Kotlin
    (r'at [\w.$]+\([\w.]+\.java:\d+\)', "java", 0.90),
    (r'(NullPointerException|ClassNotFoundException|NoSuchMethodError)', "java", 0.90),
    (r'Exception in thread', "java", 0.85),

    # Rust
    (r'error\[E\d+\]:', "rust", 0.95),
    (r"panicked at '", "rust", 0.90),
    (r'thread .+ panicked', "rust", 0.90),

    # Go
    (r'panic:', "go", 0.90),
    (r'goroutine \d+ \[', "go", 0.85),

    # C/C++
    (r'Segmentation fault', "c/c++", 0.90),
    (r'core dumped', "c/c++", 0.85),
    (r'undefined reference to', "c/c++", 0.90),

    # Swift
    (r'Fatal error:', "swift", 0.85),
    (r'Thread \d+: .+ error', "swift", 0.80),

    # Shell / System
    (r'command not found', "shell", 0.80),
    (r'Permission denied', "shell", 0.75),
    (r'No such file or directory', "shell", 0.75),
    (r'ENOENT|EACCES|EPERM|EISDIR', "shell", 0.85),

    # Build tools
    (r'BUILD FAILED', "build", 0.90),
    (r'COMPILATION ERROR', "build", 0.95),
    (r'error:.*failed', "build", 0.70),

    # Docker / Kubernetes
    (r'Error response from daemon', "docker", 0.90),
    (r'CrashLoopBackOff|ImagePullBackOff', "kubernetes", 0.95),
    (r'OOMKilled', "kubernetes", 0.95),

    # Generic
    (r'Error:', "generic", 0.50),
    (r'FATAL|CRITICAL', "generic", 0.60),
    (r'failed with exit code', "generic", 0.70),
]


def detect_error(text: str) -> Tuple[bool, str, float, str]:
    """
    Detect if text contains an error or stack trace.

    Returns:
        Tuple of (is_error, language, confidence, matched_pattern)
    """
    if not text or len(text.strip()) < 15:
        return False, "", 0, ""

    best_match = (False, "", 0, "")

    for pattern, language, confidence in ERROR_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            if confidence > best_match[2]:
                best_match = (True, language, confidence, pattern)

    return best_match


def extract_error_context(text: str) -> dict:
    """
    Extract structured info from an error for better AI analysis.

    Returns dict with: error_type, error_message, file, line, language
    """
    info = {
        "error_type": "",
        "error_message": "",
        "file": "",
        "line": "",
        "language": "",
    }

    # Python: extract error type and message
    py_match = re.search(r'(\w+Error|\w+Exception): (.+?)$', text, re.MULTILINE)
    if py_match:
        info["error_type"] = py_match.group(1)
        info["error_message"] = py_match.group(2).strip()
        info["language"] = "python"

    # Extract file and line number
    file_match = re.search(r'File "(.+?)", line (\d+)', text)
    if file_match:
        info["file"] = file_match.group(1)
        info["line"] = file_match.group(2)

    # JavaScript
    js_match = re.search(r'(TypeError|ReferenceError|SyntaxError): (.+?)$', text, re.MULTILINE)
    if js_match and not info["error_type"]:
        info["error_type"] = js_match.group(1)
        info["error_message"] = js_match.group(2).strip()
        info["language"] = "javascript"

    # Java
    java_match = re.search(r'([\w.]*Exception|[\w.]*Error): (.+?)$', text, re.MULTILINE)
    if java_match and not info["error_type"]:
        info["error_type"] = java_match.group(1)
        info["error_message"] = java_match.group(2).strip()
        info["language"] = "java"

    return info


async def auto_debug(error_text: str) -> str:
    """
    Auto-generate a fix for an error using AI.

    Args:
        error_text: The error/stack trace text.

    Returns:
        AI-generated fix and explanation.
    """
    from ai_router import route_to_ai

    is_error, language, confidence, _ = detect_error(error_text)
    if not is_error:
        return ""

    context = extract_error_context(error_text)

    prompt = (
        f"🐛 AUTO-DEBUG: The user has an error in their {language or 'code'}.\n"
        f"Error type: {context['error_type'] or 'Unknown'}\n"
        f"Error: {context['error_message'] or 'See stack trace below'}\n"
        f"{'File: ' + context['file'] if context['file'] else ''}\n"
        f"{'Line: ' + context['line'] if context['line'] else ''}\n\n"
        f"Full error:\n```\n{error_text[:3000]}\n```\n\n"
        "Provide:\n"
        "1. 🔍 Root Cause (1 line)\n"
        "2. ✅ Fix (with corrected code)\n"
        "3. 🛡️ How to prevent this in the future"
    )

    system_prompt = (
        "You are an expert debugger. You receive error messages and stack traces. "
        "Provide clear, concise, actionable fixes. Include corrected code when applicable. "
        "Be direct — the user needs an answer fast."
    )

    result = await route_to_ai("default", prompt, system_prompt=system_prompt)
    return result or "Could not auto-debug this error."


def is_typed_text_an_error(text: str) -> bool:
    """
    Quick check if typed/pasted text is likely an error.
    Used by the daemon to detect errors in the typing buffer.
    """
    is_error, _, confidence, _ = detect_error(text)
    return is_error and confidence >= 0.70
