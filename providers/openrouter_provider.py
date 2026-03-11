"""
HotWire - OpenRouter Provider
Access 100s of models (GPT-4, Claude, Gemini, Llama, Mistral, etc.)
through a single OpenRouter API key.

OpenRouter uses the OpenAI-compatible API format, so we extend OpenAI's
client with a custom base URL.
"""

from typing import Optional
from .base import BaseProvider


# Popular OpenRouter models
OPENROUTER_MODELS = {
    # OpenAI
    "gpt-4o": "openai/gpt-4o",
    "gpt-4-turbo": "openai/gpt-4-turbo",
    "gpt-4": "openai/gpt-4",
    "gpt-3.5-turbo": "openai/gpt-3.5-turbo",

    # Anthropic
    "claude-sonnet": "anthropic/claude-sonnet-4-20250514",
    "claude-3.5-sonnet": "anthropic/claude-3.5-sonnet",
    "claude-3-haiku": "anthropic/claude-3-haiku",
    "claude-3-opus": "anthropic/claude-3-opus",

    # Google
    "gemini-2.0-flash": "google/gemini-2.0-flash-001",
    "gemini-pro": "google/gemini-pro",
    "gemini-1.5-pro": "google/gemini-pro-1.5",

    # Meta Llama
    "llama-3.1-70b": "meta-llama/llama-3.1-70b-instruct",
    "llama-3.1-8b": "meta-llama/llama-3.1-8b-instruct",
    "llama-3-70b": "meta-llama/llama-3-70b-instruct",

    # Mistral
    "mistral-large": "mistralai/mistral-large",
    "mistral-medium": "mistralai/mistral-medium",
    "mixtral-8x7b": "mistralai/mixtral-8x7b-instruct",

    # Others
    "deepseek-v3": "deepseek/deepseek-chat",
    "deepseek-r1": "deepseek/deepseek-r1",
    "qwen-72b": "qwen/qwen-2.5-72b-instruct",
    "command-r-plus": "cohere/command-r-plus",
    "yi-large": "01-ai/yi-large",
}


class OpenRouterProvider(BaseProvider):
    """
    OpenRouter API provider — access 100s of models with one API key.
    Uses the OpenAI-compatible API format with a different base URL.
    
    Get your API key at: https://openrouter.ai/keys
    Browse models at: https://openrouter.ai/models
    """

    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

    @property
    def name(self) -> str:
        return "openrouter"

    def _resolve_model(self, model_name: str) -> str:
        """
        Resolve a short model name to an OpenRouter model ID.
        Users can use short names ('gpt-4o', 'claude-sonnet') or
        full OpenRouter IDs ('openai/gpt-4o').
        """
        if "/" in model_name:
            # Already a full OpenRouter model ID
            return model_name
        return OPENROUTER_MODELS.get(model_name, model_name)

    async def generate(self, prompt: str, context: str = "",
                       system_prompt: Optional[str] = None) -> str:
        if not self.validate_key():
            return (
                "❌ OpenRouter API key not configured.\n"
                "Get your key at: https://openrouter.ai/keys\n"
                "Add it to ~/.hotwire/config.yaml under providers.openrouter.api_key"
            )

        try:
            import openai
            import httpx

            # Bypass SSL verification for OpenRouter
            http_client = httpx.AsyncClient(verify=False)

            client = openai.AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.OPENROUTER_BASE_URL,
                http_client=http_client,
            )

            messages = [
                {"role": "system", "content": self._get_system_prompt(system_prompt)}
            ]

            if context:
                messages.append({
                    "role": "user",
                    "content": f"Context from the active application:\n{context}"
                })

            messages.append({"role": "user", "content": prompt})

            resolved_model = self._resolve_model(self.model or "gpt-4o")

            response = await client.chat.completions.create(
                model=resolved_model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                extra_headers={
                    "HTTP-Referer": "https://hotwire.local",
                    "X-Title": "HotWire",
                },
            )

            return response.choices[0].message.content or ""

        except openai.AuthenticationError:
            return "❌ Invalid OpenRouter API key. Get one at https://openrouter.ai/keys"
        except openai.RateLimitError:
            return "⏳ OpenRouter rate limit reached. Try again or switch models."
        except Exception as e:
            return f"❌ OpenRouter error: {str(e)}"


class OpenRouterModelSelector:
    """
    Helper to let users pick models dynamically.
    Use 'hey router:model_name, prompt' to specify a model.
    """

    @staticmethod
    def parse_model_from_trigger(trigger_text: str) -> tuple:
        """
        Parse 'router:gpt-4o' or 'openrouter:claude-sonnet' from trigger.
        Returns (model_name, remaining_text).
        """
        import re
        match = re.search(
            r"(?:open\s*)?router\s*:\s*(\S+)",
            trigger_text, re.IGNORECASE
        )
        if match:
            model = match.group(1).strip().strip(",")
            remaining = trigger_text[:match.start()] + trigger_text[match.end():]
            return model, remaining.strip().lstrip(",").strip()
        return None, trigger_text

    @staticmethod
    def list_available_models() -> str:
        """List all available OpenRouter model shortcuts."""
        lines = ["📋 Available OpenRouter Models:\n"]
        categories = {}
        for short, full in OPENROUTER_MODELS.items():
            vendor = full.split("/")[0]
            if vendor not in categories:
                categories[vendor] = []
            categories[vendor].append((short, full))

        for vendor, models in sorted(categories.items()):
            lines.append(f"  {vendor.upper()}:")
            for short, full in models:
                lines.append(f"    • {short:25s} → {full}")
            lines.append("")

        return "\n".join(lines)
