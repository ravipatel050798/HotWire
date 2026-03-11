"""
HotWire - Base AI Provider
Abstract base class for all AI providers.
"""

from abc import ABC, abstractmethod
from typing import Optional


class BaseProvider(ABC):
    """Abstract base class for AI providers."""

    def __init__(self, api_key: str = "", model: str = "", max_tokens: int = 4096,
                 temperature: float = 0.7, system_prompt: str = ""):
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.system_prompt = system_prompt

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass

    @abstractmethod
    async def generate(self, prompt: str, context: str = "",
                       system_prompt: Optional[str] = None) -> str:
        """
        Generate a response from the AI provider.
        
        Args:
            prompt: The user's prompt/question
            context: Optional surrounding context from the active app
            system_prompt: Optional override for the system prompt
            
        Returns:
            The full AI response (code, text, formulas, tables — whatever was asked)
        """
        pass

    def validate_key(self) -> bool:
        """Check if the API key is configured."""
        return bool(self.api_key and self.api_key.strip())

    def _get_system_prompt(self, override: Optional[str] = None) -> str:
        """Get the system prompt, merging base with optional override."""
        base_prompt = self.system_prompt or (
            "You are a helpful AI assistant. Provide complete, accurate responses. "
            "If asked for code, provide full working code with no truncation. "
            "If asked for formulas, provide ready-to-use formulas. "
            "If asked for data or tables, provide complete formatted data. "
            "Always give the full, complete answer."
        )
        if override:
            return f"{base_prompt}\n\nContext:\n{override}"
        return base_prompt
