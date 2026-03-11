"""
HotWire - Conversation Memory
Stores per-app conversation context (last 5 exchanges) so the AI
can understand follow-up questions like "now translate that to French".
"""

import time
from typing import Dict, List, Tuple, Optional
from collections import defaultdict


class ConversationMemory:
    """
    Per-app conversation memory with auto-expiry.
    Keeps the last N exchanges per app bundle_id.
    Clears automatically after inactivity_timeout seconds.
    """

    def __init__(self, max_exchanges: int = 5, inactivity_timeout: int = 1800):
        self.max_exchanges = max_exchanges
        self.inactivity_timeout = inactivity_timeout  # 30 minutes
        # {bundle_id: [(prompt, response, timestamp, provider), ...]}
        self._memory: Dict[str, List[Tuple[str, str, float, str]]] = defaultdict(list)

    def add_exchange(self, bundle_id: str, prompt: str, response: str, provider: str = "Assistant"):
        """Store a prompt-response exchange for an app."""
        self._cleanup_stale(bundle_id)

        self._memory[bundle_id].append((
            prompt[:500],
            response[:1000],
            time.time(),
            provider
        ))

        # Keep only last N exchanges
        if len(self._memory[bundle_id]) > self.max_exchanges:
            self._memory[bundle_id] = self._memory[bundle_id][-self.max_exchanges:]

    def get_context(self, bundle_id: str) -> str:
        """
        Build a context string from previous exchanges for this app.
        Returns a formatted string ready to inject into the system prompt.
        """
        self._cleanup_stale(bundle_id)
        exchanges = self._memory.get(bundle_id, [])

        if not exchanges:
            return ""

        context_parts = ["Previous conversation in this app:"]
        for exchange in exchanges:
            # Handle legacy 3-element tuples and new 4-element tuples
            if len(exchange) == 4:
                prompt, response, _, provider = exchange
            else:
                prompt, response, _ = exchange
                provider = "Assistant"
                
            context_parts.append(f"User: {prompt}")
            context_parts.append(f"{provider.capitalize()}: {response[:300]}")

        return "\n".join(context_parts)

    def get_last_response(self, bundle_id: str) -> Optional[str]:
        """Get the last AI response for an app (for 'translate that')."""
        exchanges = self._memory.get(bundle_id, [])
        if exchanges:
            return exchanges[-1][1]
        return None

    def clear_app(self, bundle_id: str):
        """Clear memory for a specific app."""
        self._memory.pop(bundle_id, None)

    def clear_all(self):
        """Clear all conversation memory."""
        self._memory.clear()

    def _cleanup_stale(self, bundle_id: str):
        """Remove exchanges older than inactivity_timeout."""
        if bundle_id not in self._memory:
            return

        now = time.time()
        cutoff = now - self.inactivity_timeout
        cleaned = []
        for exchange in self._memory[bundle_id]:
            if len(exchange) == 4:
                p, r, t, prov = exchange
            else:
                p, r, t = exchange
                prov = "Assistant"
            if t > cutoff:
                cleaned.append((p, r, t, prov))
                
        self._memory[bundle_id] = cleaned

    @property
    def stats(self) -> dict:
        """Get memory stats."""
        return {
            "apps_tracked": len(self._memory),
            "total_exchanges": sum(len(v) for v in self._memory.values()),
        }
