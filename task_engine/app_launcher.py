"""
HotWire - App Launcher
Open, close, and manage applications on macOS.
"""

import subprocess
from typing import Optional


class AppLauncher:
    """Launch and manage macOS applications."""

    def open_app(self, app_name: str) -> str:
        """Open an application by name."""
        try:
            result = subprocess.run(
                ["open", "-a", app_name],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return f"🚀 Opened {app_name}"
            else:
                return f"❌ Could not open '{app_name}': {result.stderr.strip()}"
        except subprocess.TimeoutExpired:
            return f"⏳ Timeout opening {app_name}"
        except Exception as e:
            return f"❌ Error: {e}"

    def open_file(self, file_path: str, app_name: Optional[str] = None) -> str:
        """Open a file, optionally with a specific application."""
        try:
            cmd = ["open"]
            if app_name:
                cmd.extend(["-a", app_name])
            cmd.append(file_path)

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                if app_name:
                    return f"📂 Opened {file_path} with {app_name}"
                return f"📂 Opened {file_path}"
            else:
                return f"❌ Could not open: {result.stderr.strip()}"
        except Exception as e:
            return f"❌ Error: {e}"

    def close_app(self, app_name: str) -> str:
        """Close an application gracefully."""
        try:
            script = f'''
            tell application "{app_name}"
                quit
            end tell
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return f"✅ Closed {app_name}"
            else:
                return f"❌ Could not close '{app_name}': {result.stderr.strip()}"
        except subprocess.TimeoutExpired:
            return f"⏳ Timeout closing {app_name}"
        except Exception as e:
            return f"❌ Error: {e}"

    def list_running_apps(self) -> str:
        """List currently running applications."""
        try:
            script = '''
            tell application "System Events"
                set appNames to name of every application process whose background only is false
                set output to ""
                repeat with appName in appNames
                    set output to output & appName & linefeed
                end repeat
                return output
            end tell
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                apps = [a.strip() for a in result.stdout.strip().split("\n") if a.strip()]
                output = f"📱 Running applications ({len(apps)}):\n"
                for app in sorted(apps):
                    output += f"  • {app}\n"
                return output
            return "❌ Could not list running apps"
        except Exception as e:
            return f"❌ Error: {e}"
