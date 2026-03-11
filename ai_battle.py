"""
HotWire — AI Battle Mode ⚔️
Query multiple AI models simultaneously and present the best answer.

ONLY activates when the user says "hey ai, ..." or doesn't specify a model.
When a specific model is named (hey claude, hey gemini), battle mode is skipped.

How it works:
  1. User types "hey ai, explain quantum computing"
  2. HotWire sends the SAME prompt to 3 models concurrently
  3. Models race to respond
  4. Results are formatted side-by-side with a best-pick summary
"""

import asyncio
import time
from typing import Dict, List, Optional, Tuple


# Default battle models (can be overridden in config)
DEFAULT_BATTLE_MODELS = {
    "gemini": "google/gemini-2.0-flash-001",
    "claude": "anthropic/claude-sonnet-4-20250514",
    "gpt": "openai/gpt-4o",
}


async def _query_model(model_name: str, model_id: str, prompt: str,
                       system_prompt: str, api_key: str) -> dict:
    """Query a single model and return timing + response."""
    import openai
    import httpx

    start = time.time()

    try:
        http_client = httpx.AsyncClient(verify=False)
        client = openai.AsyncOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            http_client=http_client,
        )

        response = await client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            max_tokens=2048,
            temperature=0.7,
            extra_headers={
                "HTTP-Referer": "https://hotwire.local",
                "X-Title": "HotWire Battle Mode",
            },
        )

        elapsed = time.time() - start
        text = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else 0

        return {
            "model": model_name,
            "model_id": model_id,
            "response": text,
            "time_seconds": round(elapsed, 2),
            "tokens": tokens,
            "success": True,
            "error": None,
        }

    except Exception as e:
        elapsed = time.time() - start
        return {
            "model": model_name,
            "model_id": model_id,
            "response": "",
            "time_seconds": round(elapsed, 2),
            "tokens": 0,
            "success": False,
            "error": str(e)[:200],
        }


async def battle(prompt: str, system_prompt: str = "",
                 battle_models: Dict[str, str] = None,
                 api_key: str = "") -> dict:
    """
    Run the same prompt against multiple models concurrently.

    Args:
        prompt: The user's question/prompt.
        system_prompt: System prompt for all models.
        battle_models: Dict of {name: model_id} to battle.
        api_key: OpenRouter API key.

    Returns:
        Dict with 'results' list and 'formatted' string.
    """
    import rich_notify

    if not battle_models:
        battle_models = DEFAULT_BATTLE_MODELS

    models = list(battle_models.keys())
    rich_notify.notify("HotWire", f"⚔️ Battle Mode! Racing {len(models)} models...", "thinking")
    print(f"\n  ⚔️  BATTLE MODE — {' vs '.join(m.upper() for m in models)}")

    # Fire all models concurrently
    tasks = [
        _query_model(name, model_id, prompt, system_prompt, api_key)
        for name, model_id in battle_models.items()
    ]

    results = await asyncio.gather(*tasks)

    # Sort by success, then by response length (favor thoroughness)
    successful = [r for r in results if r["success"]]
    failed = [r for r in results if not r["success"]]

    # Pick the winner: longest successful response (most thorough)
    winner = None
    if successful:
        winner = max(successful, key=lambda r: len(r["response"]))

    # Format the battle results
    formatted = _format_battle_results(results, winner)

    rich_notify.notify("HotWire", f"⚔️ Battle complete! Winner: {winner['model'].upper() if winner else 'None'}", "success")

    return {
        "results": results,
        "winner": winner,
        "formatted": formatted,
    }


def _format_battle_results(results: list, winner: dict) -> str:
    """Format battle results into a readable output."""
    lines = []
    lines.append("⚔️ ═══ AI BATTLE MODE ═══ ⚔️")
    lines.append("")

    for r in results:
        name = r["model"].upper()
        is_winner = winner and r["model"] == winner["model"]
        trophy = " 🏆 WINNER" if is_winner else ""

        if r["success"]:
            lines.append(f"┌─── {name}{trophy} ({'%.1f' % r['time_seconds']}s, {r['tokens']} tokens) ───")
            lines.append(f"│")
            # Indent the response
            for line in r["response"].split("\n"):
                lines.append(f"│  {line}")
            lines.append(f"│")
            lines.append(f"└{'─' * 40}")
        else:
            lines.append(f"┌─── {name} ❌ FAILED ───")
            lines.append(f"│  Error: {r['error'][:100]}")
            lines.append(f"└{'─' * 40}")

        lines.append("")

    # Summary
    successful = [r for r in results if r["success"]]
    if successful:
        fastest = min(successful, key=lambda r: r["time_seconds"])
        lines.append("📊 Battle Stats:")
        lines.append(f"   🏆 Best Answer: {winner['model'].upper() if winner else 'N/A'}")
        lines.append(f"   ⚡ Fastest: {fastest['model'].upper()} ({fastest['time_seconds']}s)")
        lines.append(f"   📊 Models: {len(successful)}/{len(results)} responded")

    return "\n".join(lines)


def should_battle(provider_name: str) -> bool:
    """
    Determine if battle mode should activate.
    Battle mode ONLY activates for generic "ai" / "default" / "router" queries.
    Specific model names (claude, gemini, gpt, etc.) skip battle mode.
    """
    generic_triggers = {"ai", "default", "router"}
    return provider_name.lower() in generic_triggers
