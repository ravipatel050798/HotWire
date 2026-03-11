"""
HotWire - Text Injector
Injects AI responses back into the active application.
Handles multi-line content (code, tables, prose) properly.
"""

import time
import pyperclip
import pyautogui
from typing import Optional
from app_detector import AppInfo


class TextInjector:
    """
    Injects text into the active application via clipboard paste.
    Works universally in every macOS app that supports paste.
    """

    def __init__(self):
        self._original_clipboard = None

    def inject(self, text: str, app_info: AppInfo, mode: str = "append") -> bool:
        """
        Inject text into the active application.
        
        Args:
            text: The text to inject (can be multi-line code, formulas, etc.)
            app_info: Info about the current app
            mode: 'replace' (overwrite selected text) or 'append' (add after)
            
        Returns:
            True if injection was successful
        """
        if not text:
            return False

        try:
            # Save current clipboard
            try:
                self._original_clipboard = pyperclip.paste()
            except Exception:
                self._original_clipboard = ""

            if mode == "replace":
                self._inject_replace(text)
            else:
                self._inject_append(text, app_info)

            # Brief pause for paste to complete
            time.sleep(0.1)

            return True

        except Exception as e:
            print(f"⚠️ Injection error: {e}")
            return False

        finally:
            # Restore original clipboard after a delay
            self._schedule_clipboard_restore()

    def _inject_replace(self, text: str):
        """Replace the selected text with the new text."""
        # The text should already be selected (from capture)
        # Just paste over it
        pyperclip.copy(text)
        time.sleep(0.05)
        pyautogui.hotkey("command", "v")

    def _inject_append(self, text: str, app_info: AppInfo):
        """Append text after the current cursor position / selection."""
        # Move to end of current selection/line
        pyautogui.press("right")  # Deselect and move to end
        time.sleep(0.05)

        # Add separator
        if app_info.is_terminal:
            # In terminal, just paste directly
            separator = "\n"
        elif app_info.is_spreadsheet:
            # In spreadsheets, move to next cell
            separator = ""
            pyautogui.press("tab")
            time.sleep(0.05)
        else:
            separator = "\n\n---\n\n"  # Visual separator

        full_text = separator + text

        # Copy to clipboard and paste
        pyperclip.copy(full_text)
        time.sleep(0.05)
        pyautogui.hotkey("command", "v")

    def _schedule_clipboard_restore(self):
        """Restore the original clipboard after a brief delay."""
        import threading

        def restore():
            time.sleep(0.5)  # Wait for paste to complete
            if self._original_clipboard is not None:
                try:
                    pyperclip.copy(self._original_clipboard)
                except Exception:
                    pass
                self._original_clipboard = None

        thread = threading.Thread(target=restore, daemon=True)
        thread.start()
