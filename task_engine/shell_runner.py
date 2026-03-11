"""
HotWire - Shell Runner
Execute safe shell commands with an allowlist.
"""

import subprocess
import shlex
from typing import Optional


# Allowlist of safe shell commands/actions
SAFE_COMMANDS = {
    "empty the trash": "osascript -e 'tell application \"Finder\" to empty trash'",
    "empty trash": "osascript -e 'tell application \"Finder\" to empty trash'",
    "disk usage": "df -h /",
    "disk space": "df -h /",
    "show disk usage": "df -h /",
    "system info": "system_profiler SPSoftwareDataType SPHardwareDataType",
    "battery": "pmset -g batt",
    "battery status": "pmset -g batt",
    "show processes": "ps aux --sort=-%cpu | head -20",
    "running processes": "ps aux --sort=-%cpu | head -20",
    "top processes": "ps aux --sort=-%cpu | head -20",
    "ip address": "ifconfig | grep 'inet ' | grep -v 127.0.0.1",
    "my ip": "ifconfig | grep 'inet ' | grep -v 127.0.0.1",
    "wifi": "networksetup -getairportnetwork en0",
    "wifi network": "networksetup -getairportnetwork en0",
    "uptime": "uptime",
    "hostname": "hostname",
    "current directory": "pwd",
    "date": "date",
    "calendar": "cal",
    "whoami": "whoami",
    "memory usage": "vm_stat | head -10",
    "cpu info": "sysctl -n machdep.cpu.brand_string",
}

# Commands that are NEVER allowed
BLOCKED_PATTERNS = [
    "rm -rf /", "rm -rf ~", "rm -rf /*",
    "sudo rm", "sudo shutdown", "sudo reboot",
    "mkfs", "dd if=", ":(){:|:&};:",
    "chmod -R 777 /", "chmod -R 000",
    "fork()", "shutdown", "reboot",
    "> /dev/sda", "mv / ", "mv /* ",
]


class ShellRunner:
    """Execute safe shell commands."""

    def execute(self, description: str) -> str:
        """
        Execute a shell command based on a natural language description.
        Uses the allowlist for known commands.
        """
        desc_lower = description.lower().strip()

        # Check for blocked patterns
        for pattern in BLOCKED_PATTERNS:
            if pattern.lower() in desc_lower:
                return f"🚫 Blocked: '{description}' matches a dangerous pattern."

        # Check allowlist
        for trigger, command in SAFE_COMMANDS.items():
            if trigger in desc_lower:
                return self._run_command(command)

        # Unknown command — don't execute arbitrary input
        return (
            f"⚠️ Unknown command: '{description}'\n"
            f"For safety, HotWire only runs pre-approved system commands.\n"
            f"Available commands:\n" +
            "\n".join(f"  • {cmd}" for cmd in sorted(SAFE_COMMANDS.keys()))
        )

    def run_raw_command(self, command: str) -> str:
        """
        Execute a raw shell command (used only when explicitly approved by safety gate).
        """
        # Final safety check
        for pattern in BLOCKED_PATTERNS:
            if pattern.lower() in command.lower():
                return f"🚫 Blocked dangerous command: {command}"

        return self._run_command(command)

    def _run_command(self, command: str) -> str:
        """Execute a shell command and return the output."""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )

            output = result.stdout.strip()
            error = result.stderr.strip()

            if result.returncode == 0:
                return f"✅ Command executed:\n{output}" if output else "✅ Command executed successfully"
            else:
                return f"⚠️ Command returned code {result.returncode}:\n{error or output}"

        except subprocess.TimeoutExpired:
            return "⏳ Command timed out (30s limit)"
        except Exception as e:
            return f"❌ Error executing command: {e}"
