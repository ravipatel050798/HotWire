"""
HotWire - Safety Gate
Three-tier safety system for local task execution.
🟢 Safe (auto-execute) | 🟡 Caution (confirm) | 🔴 Dangerous (double-confirm)
"""

import subprocess
from enum import Enum
from typing import Optional
from config import get_config


class SafetyLevel(Enum):
    SAFE = "safe"           # 🟢 Auto-execute: read-only ops
    CAUTION = "caution"     # 🟡 Confirm once: move, copy, rename
    DANGEROUS = "dangerous" # 🔴 Double-confirm: delete, shell commands


# Action → safety level mapping
ACTION_SAFETY = {
    "file_search": SafetyLevel.SAFE,
    "file_list": SafetyLevel.SAFE,
    "file_info": SafetyLevel.SAFE,
    "folder_create": SafetyLevel.CAUTION,
    "file_move": SafetyLevel.CAUTION,
    "file_copy": SafetyLevel.CAUTION,
    "file_rename": SafetyLevel.CAUTION,
    "file_organize": SafetyLevel.CAUTION,
    "app_open": SafetyLevel.SAFE,
    "app_close": SafetyLevel.CAUTION,
    "file_delete": SafetyLevel.DANGEROUS,
    "shell_command": SafetyLevel.DANGEROUS,
}


class SafetyGate:
    """Controls whether an operation can proceed based on its safety level."""

    def __init__(self):
        self.config = get_config()

    def get_safety_level(self, action: str) -> SafetyLevel:
        """Get the safety level for a given action."""
        return ACTION_SAFETY.get(action, SafetyLevel.DANGEROUS)

    def check_permission(self, action: str, description: str) -> bool:
        """
        Check if the user gives permission to execute an action.
        
        Args:
            action: The action type (e.g., 'file_delete')
            description: Human-readable description of what will happen
            
        Returns:
            True if the action is approved
        """
        level = self.get_safety_level(action)

        if level == SafetyLevel.SAFE:
            if self.config.safety.auto_execute_safe:
                return True
            return self._show_confirm_dialog(description, "ℹ️ Safe Operation")

        elif level == SafetyLevel.CAUTION:
            if not self.config.safety.confirm_caution:
                return True
            return self._show_confirm_dialog(description, "⚠️ Confirm Action")

        elif level == SafetyLevel.DANGEROUS:
            if not self.config.safety.double_confirm_dangerous:
                return self._show_confirm_dialog(description, "🔴 Dangerous Operation")
            return self._show_danger_dialog(description)

        return False

    def is_command_blocked(self, command: str) -> bool:
        """Check if a shell command is in the blocked list."""
        cmd_lower = command.lower().strip()
        for blocked in self.config.safety.blocked_commands:
            if blocked.lower() in cmd_lower:
                return True
        return False

    def _show_confirm_dialog(self, description: str, title: str) -> bool:
        """Show a macOS confirmation dialog."""
        script = f'''
        display dialog "{description}" ¬
            with title "{title}" ¬
            buttons {{"Cancel", "Proceed"}} ¬
            default button "Proceed" ¬
            with icon caution
        '''
        try:
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=60
            )
            return result.returncode == 0 and "Proceed" in result.stdout
        except subprocess.TimeoutExpired:
            return False
        except Exception:
            return False

    def _show_danger_dialog(self, description: str) -> bool:
        """Show a double-confirmation dialog for dangerous operations."""
        # First confirmation
        script1 = f'''
        display dialog "⚠️ DANGEROUS OPERATION\\n\\n{description}\\n\\nAre you sure?" ¬
            with title "🔴 Dangerous Operation" ¬
            buttons {{"Cancel", "I Understand the Risk"}} ¬
            default button "Cancel" ¬
            with icon stop
        '''
        try:
            result1 = subprocess.run(
                ["osascript", "-e", script1],
                capture_output=True, text=True, timeout=60
            )
            if result1.returncode != 0:
                return False

            # Second confirmation: type 'confirm'
            script2 = '''
            set userInput to text returned of (display dialog "Type 'confirm' to proceed:" ¬
                with title "🔴 Final Confirmation" ¬
                default answer "" ¬
                buttons {"Cancel", "Execute"} ¬
                default button "Cancel" ¬
                with icon stop)
            return userInput
            '''
            result2 = subprocess.run(
                ["osascript", "-e", script2],
                capture_output=True, text=True, timeout=60
            )
            return result2.returncode == 0 and result2.stdout.strip().lower() == "confirm"

        except subprocess.TimeoutExpired:
            return False
        except Exception:
            return False
