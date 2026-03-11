"""
HotWire - Prompt Sanitizer
Auto-detects and redacts sensitive data (API keys, passwords, credit cards, SSNs)
before sending prompts to cloud APIs.
"""

import re
from typing import Tuple, List


# Patterns for sensitive data detection
SENSITIVE_PATTERNS = [
    # API Keys (various formats)
    (r"sk-[a-zA-Z0-9]{20,}", "API_KEY", "OpenAI API key"),
    (r"sk-ant-[a-zA-Z0-9\-]{20,}", "API_KEY", "Anthropic API key"),
    (r"sk-or-v1-[a-zA-Z0-9]{40,}", "API_KEY", "OpenRouter API key"),
    (r"AIza[a-zA-Z0-9_\-]{30,}", "API_KEY", "Google API key"),
    (r"ghp_[a-zA-Z0-9]{36}", "API_KEY", "GitHub token"),
    (r"gho_[a-zA-Z0-9]{36}", "API_KEY", "GitHub OAuth token"),
    (r"glpat-[a-zA-Z0-9\-]{20,}", "API_KEY", "GitLab token"),
    (r"xox[bpors]-[a-zA-Z0-9\-]{10,}", "API_KEY", "Slack token"),
    (r"AKIA[A-Z0-9]{16}", "API_KEY", "AWS access key"),

    # Passwords in common formats
    (r"(?:password|passwd|pwd)\s*[:=]\s*['\"]?([^\s'\"]{4,})['\"]?", "PASSWORD", "Password"),
    (r"(?:secret|token|auth)\s*[:=]\s*['\"]?([^\s'\"]{8,})['\"]?", "SECRET", "Secret/Token"),

    # Credit Card Numbers (basic patterns)
    (r"\b4[0-9]{12}(?:[0-9]{3})?\b", "CREDIT_CARD", "Visa"),
    (r"\b5[1-5][0-9]{14}\b", "CREDIT_CARD", "Mastercard"),
    (r"\b3[47][0-9]{13}\b", "CREDIT_CARD", "Amex"),

    # Social Security Numbers
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN", "SSN"),

    # Private keys
    (r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----", "PRIVATE_KEY", "Private key"),

    # Connection strings
    (r"(?:mongodb|postgres|mysql|redis)://[^\s]+", "CONNECTION_STRING", "Database URL"),
]


def sanitize_prompt(prompt: str) -> Tuple[str, List[str]]:
    """
    Scan a prompt for sensitive data and redact it.
    
    Args:
        prompt: The raw prompt text
        
    Returns:
        Tuple of (sanitized_prompt, list_of_redaction_descriptions)
    """
    if not prompt:
        return prompt, []

    redactions = []
    sanitized = prompt

    for pattern, label, description in SENSITIVE_PATTERNS:
        matches = list(re.finditer(pattern, sanitized, re.IGNORECASE))
        for match in reversed(matches):  # Reverse to preserve positions
            redacted_value = f"[REDACTED_{label}]"
            sanitized = sanitized[:match.start()] + redacted_value + sanitized[match.end():]
            redactions.append(description)

    return sanitized, redactions


def check_for_sensitive_data(text: str) -> bool:
    """Quick check: does this text contain any sensitive data?"""
    for pattern, _, _ in SENSITIVE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def get_redaction_summary(redactions: List[str]) -> str:
    """Format a user-friendly summary of what was redacted."""
    if not redactions:
        return ""

    unique = list(set(redactions))
    count = len(redactions)

    if count == 1:
        return f"⚠️ Removed 1 sensitive value ({unique[0]}) before sending to AI."
    else:
        types = ", ".join(unique[:3])
        return f"⚠️ Removed {count} sensitive value(s) ({types}) before sending to AI."
