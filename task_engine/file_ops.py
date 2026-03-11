"""
HotWire - File Operations
Move, copy, delete, rename, search, organize, and inspect files.
All operations log what was changed for potential undo.
"""

import os
import shutil
import glob
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime


class FileOperations:
    """Full file system operations with logging."""

    def __init__(self):
        self.operation_log: List[Dict[str, Any]] = []

    def move_files(self, source: str, destination: str,
                   pattern: str = "*", extensions: List[str] = None) -> str:
        """Move files matching a pattern from source to destination."""
        source_path = self._resolve_path(source)
        dest_path = self._resolve_path(destination)

        if not source_path.exists():
            return f"❌ Source path not found: {source_path}"

        # Create destination if needed
        dest_path.mkdir(parents=True, exist_ok=True)

        files = self._find_files(source_path, pattern, extensions)
        if not files:
            return f"📭 No matching files found in {source_path}"

        moved = []
        errors = []
        for f in files:
            try:
                dest_file = dest_path / f.name
                shutil.move(str(f), str(dest_file))
                moved.append(f.name)
                self._log_operation("move", str(f), str(dest_file))
            except Exception as e:
                errors.append(f"{f.name}: {e}")

        result = f"✅ Moved {len(moved)} file(s) to {dest_path}"
        if moved:
            result += "\n" + "\n".join(f"  → {name}" for name in moved[:10])
            if len(moved) > 10:
                result += f"\n  ... and {len(moved) - 10} more"
        if errors:
            result += f"\n⚠️ {len(errors)} error(s):\n" + "\n".join(f"  ✗ {e}" for e in errors)

        return result

    def copy_files(self, source: str, destination: str,
                   pattern: str = "*", extensions: List[str] = None) -> str:
        """Copy files matching a pattern from source to destination."""
        source_path = self._resolve_path(source)
        dest_path = self._resolve_path(destination)

        if not source_path.exists():
            return f"❌ Source path not found: {source_path}"

        dest_path.mkdir(parents=True, exist_ok=True)

        files = self._find_files(source_path, pattern, extensions)
        if not files:
            return f"📭 No matching files found in {source_path}"

        copied = []
        errors = []
        for f in files:
            try:
                dest_file = dest_path / f.name
                if f.is_dir():
                    shutil.copytree(str(f), str(dest_file))
                else:
                    shutil.copy2(str(f), str(dest_file))
                copied.append(f.name)
                self._log_operation("copy", str(f), str(dest_file))
            except Exception as e:
                errors.append(f"{f.name}: {e}")

        result = f"✅ Copied {len(copied)} file(s) to {dest_path}"
        if errors:
            result += f"\n⚠️ {len(errors)} error(s)"

        return result

    def delete_files(self, path: str, pattern: str = "*",
                     extensions: List[str] = None, older_than_days: int = None) -> str:
        """Delete files matching criteria."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        files = self._find_files(target_path, pattern, extensions)

        # Filter by age if specified
        if older_than_days is not None:
            cutoff = time.time() - (older_than_days * 86400)
            files = [f for f in files if f.stat().st_mtime < cutoff]

        if not files:
            return f"📭 No matching files found"

        deleted = []
        errors = []
        for f in files:
            try:
                if f.is_dir():
                    shutil.rmtree(str(f))
                else:
                    f.unlink()
                deleted.append(f.name)
                self._log_operation("delete", str(f), "")
            except Exception as e:
                errors.append(f"{f.name}: {e}")

        result = f"🗑️ Deleted {len(deleted)} file(s)"
        if deleted:
            result += "\n" + "\n".join(f"  ✗ {name}" for name in deleted[:10])
            if len(deleted) > 10:
                result += f"\n  ... and {len(deleted) - 10} more"
        if errors:
            result += f"\n⚠️ {len(errors)} error(s)"

        return result

    def rename_files(self, path: str, pattern: str,
                     new_name_template: str) -> str:
        """Rename files with a template (e.g., vacation_001, vacation_002)."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        files = sorted(self._find_files(target_path, pattern))
        if not files:
            return f"📭 No matching files found"

        renamed = []
        for i, f in enumerate(files, 1):
            ext = f.suffix
            new_name = f"{new_name_template}_{i:03d}{ext}"
            new_path = f.parent / new_name
            try:
                f.rename(new_path)
                renamed.append(f"{f.name} → {new_name}")
                self._log_operation("rename", str(f), str(new_path))
            except Exception as e:
                renamed.append(f"{f.name} ✗ Error: {e}")

        return f"✅ Renamed {len(renamed)} file(s):\n" + "\n".join(f"  {r}" for r in renamed[:20])

    def search_files(self, path: str, pattern: str = "*",
                     extensions: List[str] = None, recursive: bool = True) -> str:
        """Search for files matching criteria."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        if recursive:
            if extensions:
                files = []
                for ext in extensions:
                    files.extend(target_path.rglob(f"*.{ext}"))
            else:
                files = list(target_path.rglob(pattern))
        else:
            files = list(target_path.glob(pattern))

        # Filter to files only
        files = [f for f in files if f.is_file()]

        if not files:
            return f"📭 No files found matching '{pattern}' in {target_path}"

        result = f"🔍 Found {len(files)} file(s):\n"
        for f in sorted(files)[:30]:
            size = self._format_size(f.stat().st_size)
            result += f"  📄 {f.relative_to(target_path)} ({size})\n"

        if len(files) > 30:
            result += f"  ... and {len(files) - 30} more"

        return result

    def organize_by_type(self, path: str) -> str:
        """Organize files in a directory by file type into subfolders."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        TYPE_FOLDERS = {
            "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".heic", ".tiff"],
            "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".pages"],
            "Spreadsheets": [".xls", ".xlsx", ".csv", ".numbers", ".ods"],
            "Presentations": [".ppt", ".pptx", ".key", ".odp"],
            "Videos": [".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm"],
            "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a", ".wma"],
            "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".dmg"],
            "Code": [".py", ".js", ".ts", ".html", ".css", ".java", ".cpp", ".c", ".go", ".rs", ".rb", ".swift"],
            "Data": [".json", ".xml", ".yaml", ".yml", ".sql", ".db", ".sqlite"],
        }

        # Build extension → folder mapping
        ext_to_folder = {}
        for folder, exts in TYPE_FOLDERS.items():
            for ext in exts:
                ext_to_folder[ext] = folder

        files = [f for f in target_path.iterdir() if f.is_file()]
        moved_counts = {}
        errors = []

        for f in files:
            ext = f.suffix.lower()
            folder_name = ext_to_folder.get(ext, "Other")
            dest_folder = target_path / folder_name
            dest_folder.mkdir(exist_ok=True)

            try:
                dest_file = dest_folder / f.name
                shutil.move(str(f), str(dest_file))
                moved_counts[folder_name] = moved_counts.get(folder_name, 0) + 1
                self._log_operation("organize", str(f), str(dest_file))
            except Exception as e:
                errors.append(f"{f.name}: {e}")

        result = f"📂 Organized {sum(moved_counts.values())} files:\n"
        for folder, count in sorted(moved_counts.items()):
            result += f"  📁 {folder}/  ({count} files)\n"

        if errors:
            result += f"⚠️ {len(errors)} error(s)"

        return result

    def create_folder(self, path: str) -> str:
        """Create a new folder."""
        target_path = self._resolve_path(path)
        try:
            target_path.mkdir(parents=True, exist_ok=True)
            return f"📁 Created folder: {target_path}"
        except Exception as e:
            return f"❌ Failed to create folder: {e}"

    def get_file_info(self, path: str) -> str:
        """Get information about a file or folder."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        if target_path.is_file():
            stat = target_path.stat()
            return (
                f"📄 {target_path.name}\n"
                f"  Size: {self._format_size(stat.st_size)}\n"
                f"  Type: {target_path.suffix or 'no extension'}\n"
                f"  Modified: {datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"  Location: {target_path.parent}"
            )
        else:
            # Folder info
            total_size = sum(f.stat().st_size for f in target_path.rglob("*") if f.is_file())
            file_count = sum(1 for f in target_path.rglob("*") if f.is_file())
            dir_count = sum(1 for f in target_path.rglob("*") if f.is_dir())
            return (
                f"📁 {target_path.name}/\n"
                f"  Total size: {self._format_size(total_size)}\n"
                f"  Files: {file_count}\n"
                f"  Subdirectories: {dir_count}\n"
                f"  Location: {target_path.parent}"
            )

    def list_largest_files(self, path: str, count: int = 10) -> str:
        """List the largest files in a directory."""
        target_path = self._resolve_path(path)

        if not target_path.exists():
            return f"❌ Path not found: {target_path}"

        files = [(f, f.stat().st_size) for f in target_path.rglob("*") if f.is_file()]
        files.sort(key=lambda x: x[1], reverse=True)

        result = f"📊 Top {min(count, len(files))} largest files in {target_path.name}/:\n"
        for f, size in files[:count]:
            result += f"  {self._format_size(size):>10}  {f.relative_to(target_path)}\n"

        return result

    # --- Helper methods ---

    def _resolve_path(self, path: str) -> Path:
        """Resolve a path, expanding ~ and common names."""
        path = path.strip()

        # Expand ~ to home directory
        if path.startswith("~"):
            return Path(path).expanduser()

        # Named locations
        home = Path.home()
        named_paths = {
            "desktop": home / "Desktop",
            "documents": home / "Documents",
            "downloads": home / "Downloads",
            "pictures": home / "Pictures",
            "music": home / "Music",
            "movies": home / "Movies",
            "home": home,
        }

        lower_path = path.lower()
        for name, resolved in named_paths.items():
            if lower_path.startswith(name):
                rest = path[len(name):].lstrip("/")
                return resolved / rest if rest else resolved

        # Absolute or relative path
        p = Path(path)
        if p.is_absolute():
            return p
        return Path.cwd() / p

    def _find_files(self, directory: Path, pattern: str = "*",
                    extensions: List[str] = None) -> List[Path]:
        """Find files in a directory matching criteria."""
        if extensions:
            files = []
            for ext in extensions:
                ext = ext.lstrip(".")
                files.extend(directory.glob(f"*.{ext}"))
            return [f for f in files if f.is_file()]

        return [f for f in directory.glob(pattern) if f.is_file()]

    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def _log_operation(self, operation: str, source: str, destination: str):
        """Log an operation for potential undo."""
        self.operation_log.append({
            "operation": operation,
            "source": source,
            "destination": destination,
            "timestamp": datetime.now().isoformat(),
        })
