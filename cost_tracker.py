"""
HotWire - Cost Tracker
Tracks token usage and estimated API costs per provider.
Shows cost summary in menu bar.
"""

import time
from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime, date


# OpenRouter pricing (approximate $/1M tokens)
# https://openrouter.ai/models
MODEL_PRICING = {
    # model_id: (input_price_per_1M, output_price_per_1M)
    "openai/gpt-5.4": (3.00, 12.00),
    "openai/gpt-5.4-pro": (5.00, 20.00),
    "openai/gpt-4o": (2.50, 10.00),
    "openai/gpt-4o-mini": (0.15, 0.60),
    "anthropic/claude-sonnet-4.6": (3.00, 15.00),
    "anthropic/claude-opus-4.6": (15.00, 75.00),
    "anthropic/claude-3-haiku-20240307": (0.25, 1.25),
    "google/gemini-3.1-pro-preview": (1.50, 6.00),
    "google/gemini-2.5-pro": (1.25, 5.00),
    "google/gemini-2.0-flash-001": (0.10, 0.40),
    "meta-llama/llama-3.1-70b-instruct": (0.52, 0.75),
    "meta-llama/llama-3.1-8b-instruct": (0.06, 0.06),
    "mistralai/mistral-large": (2.00, 6.00),
    "deepseek/deepseek-chat": (0.14, 0.28),
    "qwen/qwen-2.5-72b-instruct": (0.35, 0.40),
}

# Fallback pricing for unknown models
DEFAULT_PRICING = (1.00, 3.00)


def estimate_tokens(text: str) -> int:
    """
    Estimate token count from text length.
    Rule of thumb: ~4 characters per token for English.
    """
    return max(1, len(text) // 4)


class CostTracker:
    """Tracks API usage and costs."""

    def __init__(self):
        # {date_str: {model_id: {"input_tokens": N, "output_tokens": N, "calls": N}}}
        self._usage: Dict[str, Dict[str, Dict[str, int]]] = defaultdict(
            lambda: defaultdict(lambda: {"input_tokens": 0, "output_tokens": 0, "calls": 0})
        )

    def record_usage(self, model_id: str, prompt: str, response: str):
        """Record a single API call's usage."""
        today = date.today().isoformat()
        input_tokens = estimate_tokens(prompt)
        output_tokens = estimate_tokens(response)

        self._usage[today][model_id]["input_tokens"] += input_tokens
        self._usage[today][model_id]["output_tokens"] += output_tokens
        self._usage[today][model_id]["calls"] += 1

    def get_cost(self, model_id: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for a given number of tokens."""
        pricing = MODEL_PRICING.get(model_id, DEFAULT_PRICING)
        input_cost = (input_tokens / 1_000_000) * pricing[0]
        output_cost = (output_tokens / 1_000_000) * pricing[1]
        return input_cost + output_cost

    def get_today_summary(self) -> str:
        """Get today's cost summary."""
        today = date.today().isoformat()
        if today not in self._usage:
            return "Today: $0.00 (0 calls)"

        total_cost = 0.0
        total_calls = 0

        for model_id, usage in self._usage[today].items():
            cost = self.get_cost(model_id, usage["input_tokens"], usage["output_tokens"])
            total_cost += cost
            total_calls += usage["calls"]

        return f"Today: ${total_cost:.4f} ({total_calls} calls)"

    def get_month_summary(self) -> str:
        """Get current month's cost summary."""
        month_prefix = date.today().strftime("%Y-%m")
        total_cost = 0.0
        total_calls = 0

        for day_str, models in self._usage.items():
            if day_str.startswith(month_prefix):
                for model_id, usage in models.items():
                    cost = self.get_cost(model_id, usage["input_tokens"], usage["output_tokens"])
                    total_cost += cost
                    total_calls += usage["calls"]

        return f"This month: ${total_cost:.4f} ({total_calls} calls)"

    def get_detailed_breakdown(self) -> str:
        """Get detailed cost breakdown by model for today."""
        today = date.today().isoformat()
        if today not in self._usage:
            return "No API calls today."

        lines = ["📊 Today's API Usage:\n"]
        total = 0.0

        for model_id, usage in sorted(self._usage[today].items()):
            cost = self.get_cost(model_id, usage["input_tokens"], usage["output_tokens"])
            total += cost
            model_short = model_id.split("/")[-1] if "/" in model_id else model_id
            lines.append(
                f"  {model_short}: {usage['calls']} calls, "
                f"~{usage['input_tokens'] + usage['output_tokens']} tokens, "
                f"${cost:.4f}"
            )

        lines.append(f"\n  Total: ${total:.4f}")
        return "\n".join(lines)

    def get_menu_bar_text(self) -> str:
        """Short text for menu bar display."""
        today = date.today().isoformat()
        if today not in self._usage:
            return "$0.00"

        total = 0.0
        for model_id, usage in self._usage[today].items():
            total += self.get_cost(model_id, usage["input_tokens"], usage["output_tokens"])

        return f"${total:.2f}"
