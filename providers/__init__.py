"""
HotWire - AI Providers Package
OpenRouter is the sole cloud provider — one API key for all models.
"""

from .base import BaseProvider
from .openrouter_provider import OpenRouterProvider

__all__ = [
    "BaseProvider",
    "OpenRouterProvider",
]
