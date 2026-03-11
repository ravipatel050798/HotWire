"""
HotWire - Task Executor
Orchestrates local task execution: receives classified tasks and dispatches to handlers.
"""

from typing import Dict, Any
from .file_ops import FileOperations
from .app_launcher import AppLauncher
from .shell_runner import ShellRunner
from .safety_gate import SafetyGate


class TaskExecutor:
    """Orchestrator for local task execution."""

    def __init__(self):
        self.file_ops = FileOperations()
        self.app_launcher = AppLauncher()
        self.shell_runner = ShellRunner()
        self.safety_gate = SafetyGate()

    def execute(self, action: str, params: Dict[str, Any]) -> str:
        """
        Execute a local task based on classified action and params.
        
        Args:
            action: The action type (e.g., 'file_move', 'app_open')
            params: Parameters extracted by the intent classifier
            
        Returns:
            Result message
        """
        raw_prompt = params.get("raw_prompt", "")

        # Generate description for safety confirmation
        description = self._describe_action(action, params)

        # Check safety permission
        if not self.safety_gate.check_permission(action, description):
            return "🚫 Action cancelled by user."

        try:
            return self._dispatch(action, params, raw_prompt)
        except Exception as e:
            return f"❌ Task execution error: {e}"

    def _dispatch(self, action: str, params: Dict[str, Any], raw_prompt: str) -> str:
        """Dispatch to the appropriate handler."""

        # File operations
        if action == "file_move":
            source = params.get("source", "")
            dest = params.get("destination", "")
            extensions = params.get("extensions")
            if not source or not dest:
                return f"❌ Could not determine source and destination from: '{raw_prompt}'\nTry: 'move all .pdf files from Downloads to Documents'"
            return self.file_ops.move_files(source, dest, extensions=extensions)

        elif action == "file_copy":
            source = params.get("source", "")
            dest = params.get("destination", "")
            extensions = params.get("extensions")
            if not source or not dest:
                return f"❌ Could not determine source and destination.\nTry: 'copy all .png files from Desktop to Pictures'"
            return self.file_ops.copy_files(source, dest, extensions=extensions)

        elif action == "file_delete":
            path = params.get("path", params.get("source", ""))
            extensions = params.get("extensions")
            if not path:
                return "❌ Could not determine which files to delete.\nTry: 'delete all .tmp files in Downloads'"
            return self.file_ops.delete_files(path, extensions=extensions)

        elif action == "file_rename":
            path = params.get("path", params.get("source", ""))
            if not path:
                return "❌ Could not determine which files to rename."
            # Extract template from raw prompt
            template = params.get("template", "file")
            return self.file_ops.rename_files(path, "*", template)

        elif action == "file_search":
            path = params.get("path", "~")
            extensions = params.get("extensions")
            pattern = "*"
            if extensions:
                results = []
                for ext in extensions:
                    results.append(self.file_ops.search_files(path, f"*.{ext}"))
                return "\n".join(results)
            return self.file_ops.search_files(path, pattern)

        elif action == "file_list":
            path = params.get("path", ".")
            return self.file_ops.search_files(path, recursive=False)

        elif action == "file_organize":
            path = params.get("path", params.get("source", ""))
            if not path:
                return "❌ Could not determine which folder to organize.\nTry: 'organize Downloads by file type'"
            return self.file_ops.organize_by_type(path)

        elif action == "folder_create":
            path = params.get("path", "")
            if not path:
                return "❌ Could not determine folder path.\nTry: 'create folder Q1 Reports in Documents'"
            return self.file_ops.create_folder(path)

        elif action == "file_info":
            path = params.get("path", "~")
            if "largest" in raw_prompt.lower():
                return self.file_ops.list_largest_files(path)
            return self.file_ops.get_file_info(path)

        # App operations
        elif action == "app_open":
            app_name = params.get("app_name", "")
            if not app_name:
                return "❌ Could not determine which app to open.\nTry: 'open Calculator'"
            return self.app_launcher.open_app(app_name)

        elif action == "app_close":
            app_name = params.get("app_name", "")
            if not app_name:
                return "❌ Could not determine which app to close."
            return self.app_launcher.close_app(app_name)

        # Shell commands
        elif action == "shell_command":
            if self.safety_gate.is_command_blocked(raw_prompt):
                return "🚫 This command is blocked for safety."
            return self.shell_runner.execute(raw_prompt)

        else:
            return f"❓ Unknown action: {action}"

    def _describe_action(self, action: str, params: Dict[str, Any]) -> str:
        """Generate a human-readable description of the action."""
        raw = params.get("raw_prompt", action)
        descriptions = {
            "file_move": f"Move files: {raw}",
            "file_copy": f"Copy files: {raw}",
            "file_delete": f"Delete files: {raw}",
            "file_rename": f"Rename files: {raw}",
            "file_search": f"Search for files: {raw}",
            "file_list": f"List files: {raw}",
            "file_organize": f"Organize files by type: {raw}",
            "folder_create": f"Create folder: {raw}",
            "file_info": f"Get file info: {raw}",
            "app_open": f"Open app: {params.get('app_name', raw)}",
            "app_close": f"Close app: {params.get('app_name', raw)}",
            "shell_command": f"Run command: {raw}",
        }
        return descriptions.get(action, f"Execute: {raw}")
