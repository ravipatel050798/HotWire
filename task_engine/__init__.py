"""
HotWire - Task Engine Package
Handles local system operations: file ops, app launch, shell commands.
"""

from .executor import TaskExecutor
from .file_ops import FileOperations
from .app_launcher import AppLauncher
from .shell_runner import ShellRunner
from .safety_gate import SafetyGate, SafetyLevel

__all__ = [
    "TaskExecutor",
    "FileOperations",
    "AppLauncher",
    "ShellRunner",
    "SafetyGate",
    "SafetyLevel",
]
