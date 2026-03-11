"""
HotWire - Git Helper
Git integration for summarizing changes, generating commit messages,
and showing repository status.

Triggers:
    "hey ai, summarize my git changes"
    "hey ai, write a commit message"
    "hey ai, show git status"
"""

import subprocess
from typing import Optional
from pathlib import Path


class GitHelper:
    """Git operations for AI-powered commit messages and change summaries."""

    def __init__(self, repo_path: Optional[str] = None):
        self.repo_path = repo_path

    def _run_git(self, *args, cwd: Optional[str] = None) -> Optional[str]:
        """Run a git command and return output."""
        try:
            result = subprocess.run(
                ["git"] + list(args),
                capture_output=True,
                text=True,
                timeout=15,
                cwd=cwd or self.repo_path,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except Exception:
            return None

    def find_repo(self) -> Optional[str]:
        """Find the nearest git repo from CWD or common locations."""
        # Try current directory first
        result = self._run_git("rev-parse", "--show-toplevel", cwd=".")
        if result:
            self.repo_path = result
            return result

        # Try home directory subdirectories
        home = Path.home()
        for candidate in [home / "Desktop", home / "Documents", home / "Projects"]:
            if candidate.exists():
                result = self._run_git("rev-parse", "--show-toplevel", cwd=str(candidate))
                if result:
                    self.repo_path = result
                    return result

        return None

    def get_status(self) -> str:
        """Get git status summary."""
        if not self.repo_path:
            self.find_repo()

        status = self._run_git("status", "--short")
        if status is None:
            return "❌ Not in a git repository."

        branch = self._run_git("branch", "--show-current") or "unknown"
        ahead_behind = self._run_git("rev-list", "--left-right", "--count", f"HEAD...origin/{branch}")

        output = f"📂 Repository: {Path(self.repo_path).name}\n"
        output += f"🌿 Branch: {branch}\n"

        if ahead_behind:
            parts = ahead_behind.split()
            if len(parts) == 2:
                ahead, behind = parts
                if int(ahead) > 0:
                    output += f"⬆️  {ahead} commits ahead\n"
                if int(behind) > 0:
                    output += f"⬇️  {behind} commits behind\n"

        if status:
            output += f"\n📝 Changes:\n{status}\n"
        else:
            output += "\n✅ Working tree clean\n"

        return output

    def get_diff_for_ai(self, staged_only: bool = True) -> str:
        """Get diff content formatted for AI summarization."""
        if not self.repo_path:
            self.find_repo()

        if staged_only:
            diff = self._run_git("diff", "--staged")
        else:
            diff = self._run_git("diff")

        if not diff:
            # Try unstaged if staged was empty
            if staged_only:
                diff = self._run_git("diff")

        if not diff:
            return "No changes detected."

        # Truncate very long diffs
        if len(diff) > 3000:
            diff = diff[:3000] + "\n... (diff truncated for AI context)"

        return diff

    def get_recent_log(self, count: int = 5) -> str:
        """Get recent commit log."""
        if not self.repo_path:
            self.find_repo()

        log = self._run_git("log", f"-{count}", "--oneline", "--decorate")
        if not log:
            return "No commit history."

        return f"📜 Recent commits:\n{log}"

    def build_commit_prompt(self) -> str:
        """Build a prompt for AI to generate a commit message."""
        diff = self.get_diff_for_ai(staged_only=True)
        if diff == "No changes detected.":
            return "No staged changes. Stage files first with 'git add'."

        return (
            f"Write a concise, conventional commit message for these changes. "
            f"Use the format: type(scope): description\n"
            f"Types: feat, fix, refactor, docs, style, test, chore\n\n"
            f"Git diff:\n{diff}"
        )

    def build_summary_prompt(self) -> str:
        """Build a prompt for AI to summarize changes."""
        diff = self.get_diff_for_ai(staged_only=False)
        status = self.get_status()

        return (
            f"Summarize these git changes in 3-5 bullet points. "
            f"Focus on what was changed and why it matters.\n\n"
            f"{status}\n\nDiff:\n{diff}"
        )

    @staticmethod
    def is_git_trigger(prompt: str) -> bool:
        """Check if a prompt is a git-related trigger."""
        lower = prompt.lower()
        git_keywords = [
            "git change", "git status", "git diff", "commit message",
            "git log", "git summary", "summarize my git", "write a commit",
            "show git", "my changes"
        ]
        return any(kw in lower for kw in git_keywords)
