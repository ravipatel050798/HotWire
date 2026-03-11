"""
HotWire - Hotkey Listener
Registers a global system-wide hotkey that works regardless of which app is in focus.
"""

import sys
import asyncio
import threading
import subprocess
from pynput import keyboard
from typing import Callable, Optional


class HotkeyListener:
    """
    Global hotkey listener that works in every macOS application.
    Listens at the OS level, so it doesn't matter what app is active.
    """

    def __init__(self, hotkey_combo: str = "cmd+shift+enter", callback: Callable = None):
        self.callback = callback
        self.hotkey_combo = hotkey_combo
        self._listener = None
        self._running = False
        self._parse_hotkey(hotkey_combo)

    def _parse_hotkey(self, combo: str):
        """Parse hotkey string like 'cmd+shift+enter' into pynput format."""
        parts = [p.strip().lower() for p in combo.split("+")]
        self._modifier_keys = set()
        self._trigger_key = None

        key_map = {
            "cmd": keyboard.Key.cmd,
            "command": keyboard.Key.cmd,
            "ctrl": keyboard.Key.ctrl,
            "control": keyboard.Key.ctrl,
            "alt": keyboard.Key.alt,
            "option": keyboard.Key.alt,
            "shift": keyboard.Key.shift,
        }

        trigger_map = {
            "enter": keyboard.Key.enter,
            "return": keyboard.Key.enter,
            "space": keyboard.Key.space,
            "tab": keyboard.Key.tab,
            "escape": keyboard.Key.esc,
            "esc": keyboard.Key.esc,
        }

        for part in parts:
            if part in key_map:
                self._modifier_keys.add(key_map[part])
            elif part in trigger_map:
                self._trigger_key = trigger_map[part]
            elif len(part) == 1:
                self._trigger_key = keyboard.KeyCode.from_char(part)
            else:
                print(f"⚠️ Unknown key: {part}")

        self._pressed_keys = set()

    def start(self):
        """Start listening for the global hotkey."""
        self._running = True
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()
        print(f"🎹 Hotkey listener active: {self.hotkey_combo}")

    def stop(self):
        """Stop listening."""
        self._running = False
        if self._listener:
            self._listener.stop()

    def _on_press(self, key):
        """Handle key press events."""
        if not self._running:
            return

        self._pressed_keys.add(key)

        # Check if all modifiers + trigger key are pressed
        modifiers_pressed = all(
            any(self._key_matches(pressed, mod) for pressed in self._pressed_keys)
            for mod in self._modifier_keys
        )

        trigger_pressed = any(
            self._key_matches(pressed, self._trigger_key)
            for pressed in self._pressed_keys
        ) if self._trigger_key else False

        if modifiers_pressed and trigger_pressed:
            self._pressed_keys.clear()
            if self.callback:
                # Run callback in a separate thread to not block the listener
                thread = threading.Thread(target=self.callback, daemon=True)
                thread.start()

    def _on_release(self, key):
        """Handle key release events."""
        self._pressed_keys.discard(key)

    def _key_matches(self, key1, key2) -> bool:
        """Check if two keys match (handles different key representations)."""
        if key1 == key2:
            return True

        # Handle left/right modifier variants
        try:
            if hasattr(key1, 'name') and hasattr(key2, 'name'):
                name1 = key1.name.replace('_l', '').replace('_r', '')
                name2 = key2.name.replace('_l', '').replace('_r', '')
                return name1 == name2
        except (AttributeError, ValueError):
            pass

        return False


def show_notification(title: str, message: str):
    """Show a macOS notification."""
    try:
        script = f'''
        display notification "{message}" with title "{title}" sound name "Glass"
        '''
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, timeout=5
        )
    except Exception:
        pass
