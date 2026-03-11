"""
HotWire - Prompt Parser
Detects AI trigger words and extracts the clean prompt.
Also handles custom shortcut expansion.
"""

import re
from typing import Tuple, Optional
from config import get_config


# Trigger patterns: maps keywords to provider names
TRIGGER_PATTERNS = {
    # OpenAI / ChatGPT
    r"hey\s+(?:chat\s*gpt|gpt|openai)": "openai",
    r"(?:ask|tell)\s+(?:chat\s*gpt|gpt)": "openai",

    # Anthropic Claude
    r"hey\s+claude": "claude",
    r"(?:ask|tell)\s+claude": "claude",

    # Google Gemini
    r"hey\s+gemini": "gemini",
    r"(?:ask|tell)\s+gemini": "gemini",

    # Meta Llama (via OpenRouter)
    r"hey\s+llama": "llama",
    r"(?:ask|tell)\s+llama": "llama",

    # Mistral (via OpenRouter)
    r"hey\s+mistral": "mistral",
    r"(?:ask|tell)\s+mistral": "mistral",

    # DeepSeek (via OpenRouter)
    r"hey\s+deepseek": "deepseek",
    r"(?:ask|tell)\s+deepseek": "deepseek",

    # Qwen (via OpenRouter)
    r"hey\s+qwen": "qwen",
    r"(?:ask|tell)\s+qwen": "qwen",

    # Request Models (Olmo, Banana, Grok, Embeddings)
    r"hey\s+olmo": "olmo",
    r"hey\s+(?:nano\s+)?banana": "banana",
    r"hey\s+grok": "grok",
    r"hey\s+gte": "gte",
    r"hey\s+e5": "e5",
    r"hey\s+paraphrase": "paraphrase",
    r"hey\s+minilm": "minilm",

    # Generic AI (uses default provider)
    r"hey\s+ai": "default",
    r"(?:ask|tell)\s+ai": "default",
}


def parse_prompt(raw_text: str) -> Tuple[str, str]:
    """
    Parse raw captured text to extract the AI provider and clean prompt.
    
    Args:
        raw_text: The text captured from the active application
        
    Returns:
        Tuple of (provider_name, clean_prompt)
        If no trigger word found, uses default_provider from config.
    """
    if not raw_text or not raw_text.strip():
        return ("default", "")

    text = raw_text.strip()
    config = get_config()

    # Step 1: Check for custom shortcuts (/fix, /sum, /code, etc.)
    expanded = _expand_shortcuts(text, config.shortcuts)
    if expanded != text:
        # Shortcut was found and expanded
        return (config.default_provider, expanded)

    # Step 2: Check for trigger patterns
    for pattern, provider in TRIGGER_PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # Remove the trigger phrase from the prompt
            clean = text[:match.start()] + text[match.end():]
            clean = clean.strip().lstrip(",").lstrip(":").strip()

            # Resolve 'default' to actual provider
            if provider == "default":
                provider = config.default_provider

            return (provider, clean)

    # Step 3: No trigger word → use default provider with full text
    return (config.default_provider, text)


def _expand_shortcuts(text: str, shortcuts: dict) -> str:
    """
    Expand custom shortcut prefixes.
    
    E.g., "/fix this is a sentance" → "Fix the grammar and spelling in the following text: this is a sentance"
    """
    for prefix, expansion in shortcuts.items():
        if text.lower().startswith(prefix.lower()):
            remainder = text[len(prefix):].strip()
            return f"{expansion} {remainder}"

    return text


def extract_provider_name(text: str) -> Optional[str]:
    """Quick check: does this text contain a provider trigger?"""
    for pattern, provider in TRIGGER_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            return provider
    return None
