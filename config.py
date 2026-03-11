"""
HotWire Configuration Module
Manages API keys, hotkeys, provider settings, and all user preferences.
"""

import os
import yaml
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Dict, Optional, List


# Default config path
CONFIG_DIR = Path.home() / ".hotwire"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
HISTORY_DB = CONFIG_DIR / "history.db"


class OpenRouterConfig(BaseModel):
    """OpenRouter unified gateway — ONE API key for ALL models."""
    api_key: str = ""
    # Maps trigger names to OpenRouter model IDs
    model_map: Dict[str, str] = Field(default_factory=lambda: {
        "openai": "openai/gpt-5.4",
        "gpt": "openai/gpt-5.4",
        "chatgpt": "openai/gpt-5.4",
        "claude": "anthropic/claude-sonnet-4.6",
        "gemini": "google/gemini-3.1-pro-preview",
        "llama": "meta-llama/llama-3.1-70b-instruct",
        "mistral": "mistralai/mistral-large",
        "deepseek": "deepseek/deepseek-chat",
        "qwen": "qwen/qwen-2.5-72b-instruct",
        "default": "openai/gpt-5.4",
    })
    max_tokens: int = 4096
    temperature: float = 0.7
    system_prompt: str = "You are a helpful AI assistant. Provide complete responses including full code, formulas, tables, and any content requested. Never truncate or summarize code."


class SafetyConfig(BaseModel):
    """Safety gate configuration."""
    auto_execute_safe: bool = True
    confirm_caution: bool = True
    double_confirm_dangerous: bool = True
    blocked_commands: List[str] = Field(default_factory=lambda: [
        "rm -rf /", "sudo rm", "mkfs", "dd if=", ":(){:|:&};:",
        "chmod -R 777 /", "shutdown", "reboot"
    ])


class Config(BaseModel):
    """Main HotWire configuration."""
    # Hotkey
    hotkey: str = "cmd+shift+enter"

    # Default AI provider when no trigger word is used
    default_provider: str = "gemini"

    # Response mode: 'replace' overwrites prompt, 'append' adds below
    response_mode: str = "append"

    # OpenRouter — ONE API key to access ALL models
    openrouter: OpenRouterConfig = Field(default_factory=OpenRouterConfig)

    # Custom shortcuts
    shortcuts: Dict[str, str] = Field(default_factory=lambda: {
        "/fix": "Fix the grammar and spelling in the following text:",
        "/sum": "Summarize the following text in 3 bullet points:",
        "/code": "Write complete, working code for the following requirement:",
        "/email": "Rewrite this as a professional email:",
        "/translate": "Translate the following to Spanish:",
        "/explain": "Explain the following in simple terms:",
    })

    # History
    history_enabled: bool = True
    history_max_entries: int = 1000

    # Safety
    safety: SafetyConfig = Field(default_factory=SafetyConfig)

    # Notifications
    show_thinking_notification: bool = True
    show_result_notification: bool = True

    # Workflow chains
    workflows: Dict[str, List[str]] = Field(default_factory=lambda: {
        "daily_cleanup": [
            "organize Downloads by file type",
            "delete all .tmp files in Downloads",
        ],
    })

    # Cost tracking
    cost_tracking_enabled: bool = True

    # Conversation memory
    memory_max_exchanges: int = 10
    memory_timeout_minutes: int = 30

    # Prompt sanitization
    sanitize_prompts: bool = True

    # ── Game-Changer Features ──────────────────────────────

    # Screenshot AI — vision model for screen/image analysis
    screenshot_model: str = "google/gemini-2.0-flash-001"

    # Voice Mode — hands-free AI via microphone
    voice_enabled: bool = False       # Opt-in (requires mic permission)
    voice_tts_enabled: bool = True    # Speak AI responses aloud
    voice_tts_voice: str = "Samantha" # macOS TTS voice

    # Real-Time Translation — auto-translate AI responses
    auto_translate: bool = False
    preferred_language: str = "english"

    # Rich Notifications — custom sounds per event type
    notification_sounds: bool = True
    notification_volume: float = 0.5  # 0.0 to 1.0

    # Learning Mode — learn user's writing style
    learning_mode: bool = True
    style_categories: List[str] = Field(default_factory=lambda: [
        "email", "code", "general", "creative"
    ])

    # ── Nuclear Features ──────────────────────────────────

    # AI Battle Mode — race multiple models on generic "hey ai" queries
    battle_mode: bool = True

    # Auto-Debug Detective — auto-detect and fix errors
    auto_debug: bool = True

    # Clipboard Intelligence — background clipboard analysis
    clipboard_intel: bool = True

    # Live Web Research — auto-search web for current info
    web_research: bool = True


def load_config() -> Config:
    """Load configuration from YAML file, creating defaults if needed."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                data = yaml.safe_load(f) or {}
            return Config(**data)
        except Exception as e:
            print(f"⚠️ Error loading config: {e}. Using defaults.")
            return Config()
    else:
        # Create default config file
        config = Config()
        save_config(config)
        return config


def save_config(config: Config) -> None:
    """Save configuration to YAML file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        yaml.dump(
            config.model_dump(),
            f,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )


def get_config() -> Config:
    """Get the current configuration (singleton pattern)."""
    if not hasattr(get_config, "_instance"):
        get_config._instance = load_config()
    return get_config._instance


def reload_config() -> Config:
    """Force reload configuration from file."""
    get_config._instance = load_config()
    return get_config._instance
