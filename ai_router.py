"""
HotWire - AI Router
Routes ALL prompts through OpenRouter — one API key for every model.

Trigger words like 'hey gpt', 'hey claude', 'hey gemini', 'hey llama'
all go through OpenRouter with the appropriate model.
"""

import asyncio
from typing import Optional
from config import get_config
from providers.openrouter_provider import OpenRouterProvider


def get_provider(provider_name: str) -> OpenRouterProvider:
    """
    Get an OpenRouter provider configured for the specified model.
    
    All triggers (gpt, claude, gemini, llama, etc.) route through
    OpenRouter with the correct model ID.
    """
    config = get_config()
    or_config = config.openrouter
    name = provider_name.lower().strip()

    # Resolve 'default' to actual provider
    if name == "default":
        name = config.default_provider

    # Look up the model ID for this trigger name
    model_id = or_config.model_map.get(name, or_config.model_map.get("default", "openai/gpt-4o"))

    return OpenRouterProvider(
        api_key=or_config.api_key,
        model=model_id,
        max_tokens=or_config.max_tokens,
        temperature=or_config.temperature,
        system_prompt=or_config.system_prompt,
    )


async def route_to_ai(provider_name: str, prompt: str, context: str = "",
                       system_prompt: Optional[str] = None) -> str:
    """
    Route a prompt to the specified model via OpenRouter.
    """
    provider = get_provider(provider_name)
    response = await provider.generate(prompt, context, system_prompt)
    return response


def get_available_providers() -> dict:
    """Get a dict of available models and their status."""
    config = get_config()
    or_config = config.openrouter
    has_key = bool(or_config.api_key)
    status = {}

    status["openrouter"] = {
        "configured": has_key,
        "model": "Unified Gateway",
        "is_gateway": True,
    }

    for trigger, model_id in or_config.model_map.items():
        if trigger not in ("default", "gpt", "chatgpt"):
            status[trigger] = {
                "configured": has_key,
                "model": model_id,
            }

    return status
