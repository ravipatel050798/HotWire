"""
HotWire - App Detector
Detects the frontmost (active) application on macOS.
Uses NSWorkspace to get app name, bundle ID, and category.
"""

import subprocess
import re
from typing import Optional, Tuple


# App category mappings by bundle ID prefix or app name
APP_CATEGORIES = {
    # Microsoft Office
    "com.microsoft.Word": "office",
    "com.microsoft.Excel": "spreadsheet",
    "com.microsoft.PowerPoint": "presentation",
    "com.microsoft.Outlook": "email",
    "com.microsoft.onenote.mac": "notes",
    "com.microsoft.teams": "communication",

    # Apple iWork
    "com.apple.iWork.Pages": "office",
    "com.apple.iWork.Numbers": "spreadsheet",
    "com.apple.iWork.Keynote": "presentation",

    # Browsers
    "com.apple.Safari": "browser",
    "com.google.Chrome": "browser",
    "org.mozilla.firefox": "browser",
    "company.thebrowser.Browser": "browser",  # Arc

    # Communication
    "com.tinyspeck.slackmacgap": "communication",
    "com.hnc.Discord": "communication",
    "com.apple.MobileSMS": "communication",
    "com.whatsapp.WhatsApp": "communication",

    # Text Editors
    "com.apple.TextEdit": "text_editor",
    "com.sublimetext.4": "code_editor",
    "com.sublimetext.3": "code_editor",
    "com.microsoft.VSCode": "code_editor",
    "com.visualstudio.code.oss": "code_editor",

    # Notes
    "com.apple.Notes": "notes",
    "notion.id": "notes",
    "md.obsidian": "notes",

    # Terminals
    "com.apple.Terminal": "terminal",
    "com.googlecode.iterm2": "terminal",
    "dev.warp.Warp-Stable": "terminal",

    # Code Editors / IDEs
    "com.apple.dt.Xcode": "code_editor",
    "com.jetbrains.intellij": "code_editor",
    "com.jetbrains.pycharm": "code_editor",

    # Email
    "com.apple.mail": "email",

    # Creative
    "com.adobe.Photoshop": "creative",
    "com.figma.Desktop": "creative",
    "com.bohemiancoding.sketch3": "creative",

    # PDF
    "com.apple.Preview": "pdf",
    "com.adobe.Acrobat.Pro": "pdf",
}


class AppInfo:
    """Information about the active application."""

    def __init__(self, name: str = "", bundle_id: str = "", category: str = "unknown"):
        self.name = name
        self.bundle_id = bundle_id
        self.category = category

    def __repr__(self):
        return f"AppInfo(name='{self.name}', bundle_id='{self.bundle_id}', category='{self.category}')"

    @property
    def is_office(self) -> bool:
        return self.category in ("office", "spreadsheet", "presentation")

    @property
    def is_code_editor(self) -> bool:
        return self.category == "code_editor"

    @property
    def is_terminal(self) -> bool:
        return self.category == "terminal"

    @property
    def is_browser(self) -> bool:
        return self.category == "browser"

    @property
    def is_spreadsheet(self) -> bool:
        return self.category == "spreadsheet"

    @property
    def is_presentation(self) -> bool:
        return self.category == "presentation"

    @property
    def is_markdown_app(self) -> bool:
        return self.bundle_id in ("md.obsidian", "notion.id") or self.category == "notes"

    @property
    def is_email(self) -> bool:
        return self.category == "email"


def detect_frontmost_app() -> AppInfo:
    """
    Detect the frontmost (active) application using AppleScript.
    Returns AppInfo with name, bundle ID, and category.
    """
    try:
        # Get app name
        name_script = '''
        tell application "System Events"
            set frontApp to name of first application process whose frontmost is true
        end tell
        return frontApp
        '''
        name_result = subprocess.run(
            ["osascript", "-e", name_script],
            capture_output=True, text=True, timeout=5
        )
        app_name = name_result.stdout.strip()

        # Get bundle ID
        bundle_script = f'''
        try
            return id of application "{app_name}"
        on error
            return "unknown"
        end try
        '''
        bundle_result = subprocess.run(
            ["osascript", "-e", bundle_script],
            capture_output=True, text=True, timeout=5
        )
        bundle_id = bundle_result.stdout.strip()

        # Determine category
        category = _get_category(bundle_id, app_name)

        return AppInfo(name=app_name, bundle_id=bundle_id, category=category)

    except subprocess.TimeoutExpired:
        return AppInfo(name="Unknown", bundle_id="", category="unknown")
    except Exception as e:
        print(f"⚠️ App detection error: {e}")
        return AppInfo(name="Unknown", bundle_id="", category="unknown")


def _get_category(bundle_id: str, app_name: str) -> str:
    """Determine app category from bundle ID or app name."""
    # Direct match
    if bundle_id in APP_CATEGORIES:
        return APP_CATEGORIES[bundle_id]

    # Partial match on bundle ID
    for known_id, category in APP_CATEGORIES.items():
        if bundle_id.startswith(known_id.rsplit(".", 1)[0]):
            return category

    # Name-based fallback
    name_lower = app_name.lower()

    if any(x in name_lower for x in ["terminal", "iterm", "warp", "hyper"]):
        return "terminal"
    if any(x in name_lower for x in ["code", "studio", "sublime", "atom", "vim", "neovim", "emacs"]):
        return "code_editor"
    if any(x in name_lower for x in ["chrome", "firefox", "safari", "brave", "edge", "arc"]):
        return "browser"
    if any(x in name_lower for x in ["word", "pages", "docs"]):
        return "office"
    if any(x in name_lower for x in ["excel", "numbers", "sheets", "calc"]):
        return "spreadsheet"
    if any(x in name_lower for x in ["powerpoint", "keynote", "slides", "impress"]):
        return "presentation"
    if any(x in name_lower for x in ["mail", "outlook"]):
        return "email"
    if any(x in name_lower for x in ["slack", "discord", "teams", "zoom", "messages"]):
        return "communication"
    if any(x in name_lower for x in ["note", "obsidian", "notion", "bear"]):
        return "notes"

    return "unknown"


def get_adapter_for_app(app_info: AppInfo):
    """
    Get the best app adapter for the detected application.
    Returns an adapter instance.
    """
    from app_adapters import (
        BaseAdapter, OfficeAdapter, IWorkAdapter,
        BrowserAdapter, TerminalAdapter, EmailAdapter
    )

    # Email apps (Outlook, Apple Mail)
    if app_info.is_email:
        return EmailAdapter(app_info)

    # Browsers — check if the user is in Gmail/webmail
    if app_info.is_browser:
        if _is_browser_email(app_info):
            return EmailAdapter(app_info)
        return BrowserAdapter(app_info)

    # Office apps (Microsoft)
    if app_info.bundle_id.startswith("com.microsoft.") and app_info.is_office:
        return OfficeAdapter(app_info)

    # iWork apps (Apple)
    if app_info.bundle_id.startswith("com.apple.iWork."):
        return IWorkAdapter(app_info)

    # Terminals
    if app_info.is_terminal:
        return TerminalAdapter(app_info)

    # Everything else → universal clipboard adapter
    return BaseAdapter(app_info)


def _is_browser_email(app_info: AppInfo) -> bool:
    """
    Check if the browser is currently showing an email compose window
    (Gmail, Outlook Web, Yahoo Mail, etc.) by reading the window title.
    """
    try:
        script = '''
        tell application "System Events"
            set frontProcess to first application process whose frontmost is true
            return name of front window of frontProcess
        end tell
        '''
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=3
        )
        title = result.stdout.strip().lower()
        email_indicators = [
            "gmail", "inbox", "compose", "mail.google",
            "outlook.live", "outlook.office", "outlook -",
            "yahoo mail", "protonmail", "zoho mail",
            "new message", "reply", "forward",
        ]
        return any(indicator in title for indicator in email_indicators)
    except Exception:
        return False
