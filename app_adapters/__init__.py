"""
HotWire - App Adapters Package
Provides app-specific adapters for smart interaction.
Falls back to BaseAdapter (clipboard) for unknown apps.
"""

from .base_adapter import BaseAdapter
from .office_adapter import OfficeAdapter
from .iwork_adapter import IWorkAdapter
from .browser_adapter import BrowserAdapter
from .terminal_adapter import TerminalAdapter
from .email_adapter import EmailAdapter

__all__ = [
    "BaseAdapter",
    "OfficeAdapter",
    "IWorkAdapter",
    "BrowserAdapter",
    "TerminalAdapter",
    "EmailAdapter",
]
