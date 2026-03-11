"""
HotWire — Rich Notification System
Custom sounds and enhanced macOS notifications for different events.
Uses macOS built-in system sounds — no external files needed.
"""

import subprocess
import threading
from typing import Optional


# Map event types to macOS system sounds
# These live in /System/Library/Sounds/
SOUND_MAP = {
    "thinking":   "Glass",      # Subtle glass ping when AI starts thinking
    "success":    "Hero",       # Triumphant sound when response is ready
    "error":      "Basso",      # Low tone for errors
    "wake":       "Ping",       # Bright ping for voice wake word
    "screenshot": "Tink",       # Camera-like click for screenshot
    "voice":      "Pop",        # Pop for voice input received
    "translate":  "Morse",      # Morse code sound for translation
    "file":       "Purr",       # Gentle purr for file analysis
    "warning":    "Sosumi",     # Warning sound
    "start":      "Blow",       # Start/resume sound
    "stop":       "Submarine",  # Pause/stop sound
}

# Emoji prefixes per event type
EMOJI_MAP = {
    "thinking":   "🧠",
    "success":    "✅",
    "error":      "❌",
    "wake":       "🎙️",
    "screenshot": "📸",
    "voice":      "🎤",
    "translate":  "🌐",
    "file":       "📂",
    "warning":    "⚠️",
    "start":      "🚀",
    "stop":       "⏸️",
}

# Module-level settings (set from config)
_sounds_enabled = True
_volume = 0.5


def configure(sounds_enabled: bool = True, volume: float = 0.5):
    """Configure notification preferences. Call once at startup."""
    global _sounds_enabled, _volume
    _sounds_enabled = sounds_enabled
    _volume = max(0.0, min(1.0, volume))


def _play_sound(sound_name: str):
    """Play a macOS system sound in a background thread."""
    if not _sounds_enabled:
        return

    def _play():
        try:
            sound_path = f"/System/Library/Sounds/{sound_name}.aiff"
            # afplay with volume control
            subprocess.run(
                ["afplay", "-v", str(_volume), sound_path],
                capture_output=True, timeout=5
            )
        except Exception:
            pass

    threading.Thread(target=_play, daemon=True).start()


def _show_native_notification(title: str, message: str, sound_name: Optional[str] = None):
    """Show a macOS native notification."""
    try:
        msg = message.replace('"', '\\"').replace("'", "\u2019")[:200]
        ttl = title.replace('"', '\\"')

        # Use sound in the notification if we're NOT playing a custom sound
        if sound_name and _sounds_enabled:
            script = f'display notification "{msg}" with title "{ttl}"'
        else:
            script = f'display notification "{msg}" with title "{ttl}" sound name "Glass"'

        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, timeout=3
        )
    except Exception:
        pass


def notify(title: str, message: str, event_type: str = "success"):
    """
    Show a rich notification with a custom sound.

    Args:
        title: Notification title (e.g., "HotWire")
        message: Notification body text
        event_type: One of: thinking, success, error, wake, screenshot,
                    voice, translate, file, warning, start, stop
    """
    # Get the emoji for this event type
    emoji = EMOJI_MAP.get(event_type, "🔔")

    # Prepend emoji if not already in the message
    if not message.startswith(emoji):
        display_message = f"{emoji} {message}"
    else:
        display_message = message

    # Play the custom sound
    sound_name = SOUND_MAP.get(event_type, "Glass")
    _play_sound(sound_name)

    # Show the native notification (without its own sound since we play custom)
    _show_native_notification(title, display_message, sound_name)

    # Also print to console with color
    _console_log(title, display_message, event_type)


def _console_log(title: str, message: str, event_type: str):
    """Print a formatted log line to the console."""
    # ANSI colors per event type
    colors = {
        "thinking":   "\033[36m",   # Cyan
        "success":    "\033[32m",   # Green
        "error":      "\033[31m",   # Red
        "wake":       "\033[35m",   # Magenta
        "screenshot": "\033[33m",   # Yellow
        "voice":      "\033[35m",   # Magenta
        "translate":  "\033[34m",   # Blue
        "file":       "\033[33m",   # Yellow
        "warning":    "\033[33m",   # Yellow
        "start":      "\033[32m",   # Green
        "stop":       "\033[31m",   # Red
    }
    reset = "\033[0m"
    color = colors.get(event_type, "\033[0m")
    print(f"  {color}[{title}] {message}{reset}")


# Convenience shortcuts
def thinking(message: str):
    """Show a 'thinking' notification."""
    notify("HotWire", message, "thinking")


def success(message: str):
    """Show a 'success' notification."""
    notify("HotWire", message, "success")


def error(message: str):
    """Show an 'error' notification."""
    notify("HotWire", message, "error")
