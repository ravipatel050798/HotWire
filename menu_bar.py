"""
HotWire - Menu Bar App
rumps-based macOS menu bar application for settings, status, cost tracking, and history.
"""

import rumps
import subprocess
import threading
from config import get_config, CONFIG_FILE, reload_config
from history import History
from ai_router import get_available_providers


class HotWireMenuBar(rumps.App):
    """macOS menu bar app for HotWire."""

    def __init__(self, toggle_callback=None, cost_tracker=None):
        super().__init__(
            "HotWire",
            icon=None,
            title="🤖",
            quit_button=None
        )
        self.toggle_callback = toggle_callback
        self.cost_tracker = cost_tracker
        self.is_active = True
        self.history = History()
        self._build_menu()

    def _build_menu(self):
        """Build the menu bar menu."""
        self.menu.clear()

        # Status
        status_text = "✅ Active" if self.is_active else "⏸️ Paused"
        self.menu.add(rumps.MenuItem(status_text, callback=None))
        self.menu.add(rumps.separator)

        # Toggle
        toggle_text = "⏸️ Pause" if self.is_active else "▶️ Resume"
        self.menu.add(rumps.MenuItem(toggle_text, callback=self._toggle))
        self.menu.add(rumps.separator)

        # Cost Tracker
        if self.cost_tracker:
            cost_menu = rumps.MenuItem("💰 API Costs")
            cost_menu.add(rumps.MenuItem(
                self.cost_tracker.get_today_summary(), callback=None
            ))
            cost_menu.add(rumps.MenuItem(
                self.cost_tracker.get_month_summary(), callback=None
            ))
            cost_menu.add(rumps.separator)
            cost_menu.add(rumps.MenuItem(
                "View Detailed Breakdown", callback=self._show_cost_detail
            ))
            self.menu.add(cost_menu)
            self.menu.add(rumps.separator)

        # Provider Status
        providers_menu = rumps.MenuItem("🔌 Providers")
        try:
            providers = get_available_providers()
            for name, info in providers.items():
                status = "✅" if info["configured"] else "❌"
                model = info.get("model", "default")
                providers_menu.add(rumps.MenuItem(
                    f"{status} {name.capitalize()} ({model})",
                    callback=None
                ))
        except Exception:
            providers_menu.add(rumps.MenuItem("Error loading providers", callback=None))
        self.menu.add(providers_menu)
        self.menu.add(rumps.separator)

        # Recent History
        history_menu = rumps.MenuItem("📜 Recent History")
        recent = self.history.get_recent(5)
        if recent:
            for entry in recent:
                prompt = entry["prompt"][:40]
                icon = "🤖" if entry["intent_type"] == "qa" else "⚙️"
                history_menu.add(rumps.MenuItem(f"{icon} {prompt}...", callback=None))
        else:
            history_menu.add(rumps.MenuItem("No history yet", callback=None))

        count = self.history.get_count()
        history_menu.add(rumps.separator)
        history_menu.add(rumps.MenuItem(f"Total: {count} entries", callback=None))
        self.menu.add(history_menu)
        self.menu.add(rumps.separator)

        # Settings
        self.menu.add(rumps.MenuItem("⚙️ Open Settings", callback=self._open_settings))
        self.menu.add(rumps.MenuItem("🔄 Reload Config", callback=self._reload_config))
        self.menu.add(rumps.separator)

        # Hotkey info
        config = get_config()
        self.menu.add(rumps.MenuItem(f"🎹 Hotkey: {config.hotkey}", callback=None))
        self.menu.add(rumps.separator)

        # About & Quit
        self.menu.add(rumps.MenuItem("ℹ️ About", callback=self._about))
        self.menu.add(rumps.separator)
        self.menu.add(rumps.MenuItem("🚪 Quit", callback=self._quit))

    def _toggle(self, sender):
        self.is_active = not self.is_active
        if self.toggle_callback:
            self.toggle_callback(self.is_active)
        self._build_menu()

    def _open_settings(self, sender):
        try:
            subprocess.run(["open", str(CONFIG_FILE)], check=True)
        except Exception as e:
            rumps.alert(f"Could not open settings: {e}")

    def _reload_config(self, sender):
        try:
            reload_config()
            self._build_menu()
            rumps.notification("HotWire", "Config Reloaded", "Settings reloaded.", sound=True)
        except Exception as e:
            rumps.alert(f"Error reloading config: {e}")

    def _show_cost_detail(self, sender):
        if self.cost_tracker:
            detail = self.cost_tracker.get_detailed_breakdown()
            rumps.alert(title="API Cost Breakdown", message=detail, ok="OK")

    def _about(self, sender):
        rumps.alert(
            title="HotWire v2.0",
            message=(
                "🤖 Universal AI Interface\n\n"
                "Works in every app on your Mac.\n"
                "Type a prompt, press the hotkey, get AI magic.\n\n"
                "Supports: GPT-4o, Claude, Gemini, Llama, Mistral & more\n"
                "Plus: File ops, Git, Workflows, Cost Tracking & more!\n\n"
                "Built by Ravi Patel"
            ),
            ok="Cool!"
        )

    def _quit(self, sender):
        rumps.quit_application()

    def refresh_menu(self):
        self._build_menu()
