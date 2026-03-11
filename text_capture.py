"""
HotWire - Text Capture Module
Multi-layer text capture strategy: AppleScript → Accessibility API → Clipboard
Works in ANY application on macOS.
"""

import subprocess
import time
import pyperclip
import pyautogui
from typing import Optional, Tuple
from app_detector import AppInfo


class TextCapture:
    """
    Multi-layer text capture that works in every macOS application.
    
    Layer 3 (AppleScript) → Layer 2 (Accessibility) → Layer 1 (Clipboard)
    Falls back automatically to ensure universal compatibility.
    """

    def __init__(self):
        self._original_clipboard = None

    def capture(self, app_info: AppInfo) -> str:
        """
        Capture text from the active application.
        Tries the smartest method first, falls back to universal clipboard.
        """
        text = None

        # Layer 3: AppleScript (smartest — app-specific)
        text = self._capture_applescript(app_info)
        if text:
            return text

        # Layer 2: Accessibility API
        text = self._capture_accessibility()
        if text:
            return text

        # Layer 1: Clipboard (universal — works in 100% of apps)
        text = self._capture_clipboard()
        return text or ""

    def _capture_applescript(self, app_info: AppInfo) -> Optional[str]:
        """Layer 3: Use AppleScript for app-specific text capture."""
        try:
            if app_info.is_spreadsheet:
                return self._capture_excel(app_info)
            elif app_info.category == "office":
                return self._capture_word(app_info)
            elif app_info.is_presentation:
                return self._capture_presentation(app_info)
            elif app_info.is_browser:
                return self._capture_browser(app_info)
            elif app_info.bundle_id == "com.apple.Notes":
                return self._capture_notes()
            else:
                # Try generic AppleScript selection capture
                return self._capture_generic_applescript(app_info)
        except Exception:
            return None

    def _capture_excel(self, app_info: AppInfo) -> Optional[str]:
        """Capture selected cells from Excel or Numbers."""
        if "Excel" in app_info.name:
            script = '''
            tell application "Microsoft Excel"
                try
                    set selVal to string value of selection
                    return selVal
                on error
                    return ""
                end try
            end tell
            '''
        elif "Numbers" in app_info.name:
            script = '''
            tell application "Numbers"
                try
                    tell document 1
                        tell active sheet
                            set selRange to selection range of table 1
                            set selVal to value of cells of selRange
                            set output to ""
                            repeat with rowData in selVal
                                set rowText to ""
                                repeat with cellData in rowData
                                    if rowText is not "" then set rowText to rowText & tab
                                    set rowText to rowText & (cellData as text)
                                end repeat
                                set output to output & rowText & linefeed
                            end repeat
                            return output
                        end tell
                    end tell
                on error
                    return ""
                end try
            end tell
            '''
        else:
            return None

        return self._run_applescript(script)

    def _capture_word(self, app_info: AppInfo) -> Optional[str]:
        """Capture selected text from Word or Pages."""
        if "Word" in app_info.name:
            script = '''
            tell application "Microsoft Word"
                try
                    return content of text object of selection
                on error
                    return ""
                end try
            end tell
            '''
        elif "Pages" in app_info.name:
            script = '''
            tell application "Pages"
                try
                    tell document 1
                        return body text
                    end tell
                on error
                    return ""
                end try
            end tell
            '''
        else:
            return None

        return self._run_applescript(script)

    def _capture_presentation(self, app_info: AppInfo) -> Optional[str]:
        """Capture slide content from PowerPoint or Keynote."""
        if "PowerPoint" in app_info.name:
            script = '''
            tell application "Microsoft PowerPoint"
                try
                    set currentSlide to slide index of slide range of selection of active window
                    tell active presentation
                        tell slide currentSlide
                            set slideText to ""
                            repeat with shp in shapes
                                if has text frame of shp then
                                    set slideText to slideText & (content of text range of text frame of shp) & linefeed
                                end if
                            end repeat
                            return slideText
                        end tell
                    end tell
                on error
                    return ""
                end try
            end tell
            '''
        elif "Keynote" in app_info.name:
            script = '''
            tell application "Keynote"
                try
                    tell document 1
                        set currentSlide to current slide
                        set slideText to ""
                        repeat with ti in text items of currentSlide
                            set slideText to slideText & (object text of ti) & linefeed
                        end repeat
                        return slideText
                    end tell
                on error
                    return ""
                end try
            end tell
            '''
        else:
            return None

        return self._run_applescript(script)

    def _capture_browser(self, app_info: AppInfo) -> Optional[str]:
        """Capture selected text from browsers via clipboard (universal)."""
        # Browsers are best handled via clipboard
        return None  # Fall through to clipboard

    def _capture_notes(self) -> Optional[str]:
        """Capture from Apple Notes."""
        # Notes is tricky with AppleScript, fall through to clipboard
        return None

    def _capture_generic_applescript(self, app_info: AppInfo) -> Optional[str]:
        """Try generic AppleScript to get selected text from System Events."""
        script = '''
        tell application "System Events"
            tell process "%s"
                try
                    set focusedElement to value of attribute "AXFocusedUIElement" of application process "%s"
                    set selectedText to value of attribute "AXSelectedText" of focusedElement
                    return selectedText
                on error
                    return ""
                end try
            end tell
        end tell
        ''' % (app_info.name, app_info.name)

        return self._run_applescript(script)

    def _capture_accessibility(self) -> Optional[str]:
        """Layer 2: Use macOS Accessibility API to read focused text field."""
        try:
            script = '''
            tell application "System Events"
                set frontProcess to first application process whose frontmost is true
                try
                    set focusedElement to value of attribute "AXFocusedUIElement" of frontProcess
                    set selectedText to value of attribute "AXSelectedText" of focusedElement
                    if selectedText is not "" then
                        return selectedText
                    end if
                    -- If no selection, get the full text field value
                    set fullText to value of attribute "AXValue" of focusedElement
                    return fullText
                on error
                    return ""
                end try
            end tell
            '''
            result = self._run_applescript(script)
            return result if result else None
        except Exception:
            return None

    def _capture_clipboard(self) -> Optional[str]:
        """
        Layer 1: Universal clipboard capture.
        Simulates ⌘+C to copy selected text, then reads clipboard.
        Works in 100% of apps that support copy/paste.
        """
        try:
            # Save current clipboard
            try:
                self._original_clipboard = pyperclip.paste()
            except Exception:
                self._original_clipboard = ""

            # Clear clipboard
            pyperclip.copy("")

            # Simulate ⌘+C
            pyautogui.hotkey("command", "c")
            time.sleep(0.15)  # Brief wait for clipboard to populate

            # Read clipboard
            text = pyperclip.paste()

            # If empty, try selecting the current line first
            if not text or text == "":
                # Select current line: Home → Shift+End
                pyautogui.hotkey("command", "shift", "left")  # Select to beginning
                time.sleep(0.05)
                pyautogui.hotkey("command", "c")
                time.sleep(0.15)
                text = pyperclip.paste()

            return text if text else None

        except Exception as e:
            print(f"⚠️ Clipboard capture error: {e}")
            return None

    def restore_clipboard(self):
        """Restore the original clipboard content."""
        if self._original_clipboard is not None:
            try:
                pyperclip.copy(self._original_clipboard)
            except Exception:
                pass
            self._original_clipboard = None

    def _run_applescript(self, script: str) -> Optional[str]:
        """Execute an AppleScript and return the result."""
        try:
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=10
            )
            output = result.stdout.strip()
            return output if output and output != "" else None
        except subprocess.TimeoutExpired:
            return None
        except Exception:
            return None
