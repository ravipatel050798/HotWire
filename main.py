#!/usr/bin/env python3
"""
HotWire — Universal AI Interface for Every App on Your Mac

A system-level background service that works in every single application.
Type a prompt, press a hotkey, get AI responses injected right where you're typing.

Advanced Features:
    - Conversation memory (per-app, last 5 exchanges)
    - Clipboard history (last 20 items, queryable)
    - Workflow chains (multi-step automations)
    - Cost tracking (token usage + estimates)
    - Git integration (commit messages, change summaries)
    - Prompt sanitization (auto-redact API keys, passwords)
    - Auto-detect language (from file extension in title bar)

Usage:
    python3 main.py              # Start HotWire
    python3 main.py --install    # Install as login item
"""

import sys
import os
import asyncio
import threading
import argparse

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import get_config, load_config, save_config
from hotkey_listener import HotkeyListener, show_notification
from text_capture import TextCapture
from text_injector import TextInjector
from app_detector import detect_frontmost_app, get_adapter_for_app
from prompt_parser import parse_prompt
from intent_classifier import classify_intent
from ai_router import route_to_ai
from response_formatter import ResponseFormatter
from task_engine.executor import TaskExecutor
from history import History
from menu_bar import HotWireMenuBar

# Advanced feature imports
from conversation_memory import ConversationMemory
from clipboard_history import ClipboardHistory
from workflow_engine import WorkflowEngine
from cost_tracker import CostTracker
from git_helper import GitHelper
from sanitizer import sanitize_prompt, get_redaction_summary


class HotWire:
    """Main HotWire application with all advanced features."""

    def __init__(self):
        self.config = get_config()
        self.text_capture = TextCapture()
        self.text_injector = TextInjector()
        self.task_executor = TaskExecutor()
        self.history = History()
        self.is_active = True
        self.is_processing = False

        # Advanced features
        self.memory = ConversationMemory(
            max_exchanges=self.config.memory_max_exchanges,
            inactivity_timeout=self.config.memory_timeout_minutes * 60,
        )
        self.clipboard = ClipboardHistory()
        self.workflows = WorkflowEngine()
        self.cost_tracker = CostTracker()
        self.git_helper = GitHelper()

    def on_hotkey_triggered(self):
        """Called when the global hotkey is pressed."""
        if not self.is_active:
            return

        if self.is_processing:
            show_notification("HotWire", "⏳ Already processing a request...")
            return

        self.is_processing = True

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self._process_request())
            loop.close()
        except Exception as e:
            show_notification("HotWire Error", f"❌ {str(e)[:100]}")
            print(f"Error: {e}")
        finally:
            self.is_processing = False

    async def _process_request(self):
        """Main processing pipeline with all advanced features."""

        # Step 1: Detect active app
        app_info = detect_frontmost_app()
        print(f"📱 Active app: {app_info}")

        # Step 2: Capture text
        raw_text = self.text_capture.capture(app_info)
        if not raw_text or not raw_text.strip():
            show_notification("HotWire", "📭 No text captured. Select or type text first.")
            return

        print(f"📝 Captured: {raw_text[:80]}...")

        # Step 3: Parse prompt (extract provider + clean prompt)
        provider_name, clean_prompt = parse_prompt(raw_text)
        if not clean_prompt:
            show_notification("HotWire", "📭 Empty prompt after parsing.")
            return

        print(f"🎯 Provider: {provider_name}, Prompt: {clean_prompt[:60]}...")

        # ── FEATURE: Clipboard History queries ──
        lower_prompt = clean_prompt.lower()
        if "clipboard" in lower_prompt or "last" in lower_prompt and "clip" in lower_prompt:
            if "compare" in lower_prompt:
                context = self.clipboard.compare_last_n(2)
                clean_prompt = f"{context}\n\nUser request: {clean_prompt}"
            elif "summarize" in lower_prompt and "clipboard" in lower_prompt:
                context = self.clipboard.summarize_history()
                clean_prompt = f"{context}\n\nUser request: {clean_prompt}"

        # ── FEATURE: Git integration ──
        if GitHelper.is_git_trigger(clean_prompt):
            if "commit" in lower_prompt:
                git_context = self.git_helper.build_commit_prompt()
                clean_prompt = git_context
            elif "status" in lower_prompt:
                result = self.git_helper.get_status()
                show_notification("HotWire", result[:200])
                formatter = ResponseFormatter(app_info)
                self.text_injector.inject(formatter.format(result), app_info, self.config.response_mode)
                return
            else:
                git_context = self.git_helper.build_summary_prompt()
                clean_prompt = git_context

        # ── FEATURE: Workflow chains ──
        if WorkflowEngine.is_workflow_trigger(clean_prompt):
            wf_name = WorkflowEngine.extract_workflow_name(clean_prompt)
            result = self.workflows.run_workflow(wf_name)
            show_notification("HotWire", result[:200])
            self.history.add_entry(
                intent_type="workflow",
                prompt=clean_prompt,
                response=result,
                app_name=app_info.name,
                action=f"workflow:{wf_name}",
            )
            return

        # Step 4: Classify intent (Q&A vs local task)
        intent = classify_intent(clean_prompt)
        print(f"🧠 Intent: {intent}")

        if intent.is_local_task:
            # Handle local task
            show_notification("HotWire", f"⚙️ Executing: {intent.action}...")
            result = self.task_executor.execute(intent.action, intent.params)
            show_notification("HotWire", result[:200])

            self.history.add_entry(
                intent_type="local_task",
                prompt=clean_prompt,
                response=result,
                app_name=app_info.name,
                action=intent.action,
            )

            if result and self.config.response_mode == "append":
                formatter = ResponseFormatter(app_info)
                formatted_result = formatter.format(result)
                self.text_injector.inject(formatted_result, app_info, self.config.response_mode)

        else:
            # Handle Q&A — route to AI provider
            show_notification("HotWire", f"🤖 Asking {provider_name}...")

            # Get context hint from app adapter
            formatter = ResponseFormatter(app_info)
            context_hint = formatter.get_system_prompt_hint()

            # ── FEATURE: Auto-detect programming language ──
            lang_hint = self._detect_language_from_title(app_info)
            if lang_hint:
                context_hint += f" The user is editing a {lang_hint} file — return code in {lang_hint}."

            # ── FEATURE: Conversation memory ──
            memory_context = self.memory.get_context(app_info.bundle_id)
            if memory_context:
                context_hint += f"\n\n{memory_context}"

            # ── FEATURE: Prompt sanitization ──
            sanitized_prompt = clean_prompt
            redaction_msg = ""
            if self.config.sanitize_prompts:
                sanitized_prompt, redactions = sanitize_prompt(clean_prompt)
                if redactions:
                    redaction_msg = get_redaction_summary(redactions)
                    show_notification("HotWire", redaction_msg)
                    print(f"🔒 {redaction_msg}")

            # Route to AI
            response = await route_to_ai(
                provider_name,
                sanitized_prompt,
                context="",
                system_prompt=context_hint,
            )

            if not response:
                show_notification("HotWire", "📭 Empty response from AI.")
                return

            print(f"🤖 Response ({len(response)} chars): {response[:80]}...")

            # ── FEATURE: Cost tracking ──
            if self.config.cost_tracking_enabled:
                model_id = self.config.openrouter.model_map.get(
                    provider_name, self.config.openrouter.model_map.get("default", "")
                )
                self.cost_tracker.record_usage(model_id, sanitized_prompt, response)
                print(f"💰 {self.cost_tracker.get_today_summary()}")

            # ── FEATURE: Store in conversation memory ──
            self.memory.add_exchange(app_info.bundle_id, clean_prompt, response)

            # Format and inject response
            formatted = formatter.format(response)
            self.text_injector.inject(formatted, app_info, self.config.response_mode)

            show_notification("HotWire", f"✅ {provider_name.capitalize()} response injected!")

            self.history.add_entry(
                intent_type="qa",
                prompt=clean_prompt,
                response=response[:500],
                provider=provider_name,
                app_name=app_info.name,
            )

    def _detect_language_from_title(self, app_info) -> str:
        """Auto-detect programming language from app title bar file extension."""
        if not app_info.is_code_editor:
            return ""

        # File extension → language mapping
        EXT_TO_LANG = {
            ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
            ".jsx": "React JSX", ".tsx": "React TSX",
            ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
            ".go": "Go", ".rs": "Rust", ".rb": "Ruby",
            ".cpp": "C++", ".c": "C", ".h": "C/C++ header",
            ".cs": "C#", ".php": "PHP", ".r": "R",
            ".sql": "SQL", ".html": "HTML", ".css": "CSS",
            ".sh": "Bash", ".yml": "YAML", ".yaml": "YAML",
            ".json": "JSON", ".md": "Markdown",
            ".dart": "Dart", ".lua": "Lua", ".scala": "Scala",
        }

        # Try to extract filename from app title
        import subprocess
        try:
            script = '''
            tell application "System Events"
                set frontApp to first application process whose frontmost is true
                return name of front window of frontApp
            end tell
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=3
            )
            title = result.stdout.strip()
            if title:
                for ext, lang in EXT_TO_LANG.items():
                    if ext in title.lower():
                        return lang
        except Exception:
            pass

        return ""

    def toggle_active(self, active: bool):
        """Toggle active state from menu bar."""
        self.is_active = active
        state = "active" if active else "paused"
        show_notification("HotWire", f"{'✅' if active else '⏸️'} HotWire is now {state}")

    def run(self):
        """Start HotWire."""
        print("=" * 55)
        print("  🤖 HotWire — Universal AI Interface")
        print("  Works in every app on your Mac")
        print("  v2.0 — with Memory, Workflows, Git & more")
        print("=" * 55)
        print()

        # Config summary
        print("📋 Configuration:")
        print(f"   Hotkey: {self.config.hotkey}")
        print(f"   Default provider: {self.config.default_provider}")
        print(f"   Response mode: {self.config.response_mode}")
        print()

        # OpenRouter status
        has_key = bool(self.config.openrouter.api_key)
        status = "✅ Connected" if has_key else "❌ No API key (get one at openrouter.ai/keys)"
        print(f"🌐 OpenRouter: {status}")
        if has_key:
            print("   One API key → all models:")
            for trigger, model_id in self.config.openrouter.model_map.items():
                if trigger not in ("default", "gpt", "chatgpt"):
                    print(f"   • 'hey {trigger}' → {model_id}")
        print()

        # Advanced features status
        print("⚡ Advanced Features:")
        print(f"   🧠 Conversation Memory: {self.config.memory_max_exchanges} exchanges, {self.config.memory_timeout_minutes}min timeout")
        print(f"   📋 Clipboard History: Tracking last {self.clipboard.max_items} items")
        print(f"   🔗 Workflows: {len(self.config.workflows)} defined")
        print(f"   💰 Cost Tracking: {'ON' if self.config.cost_tracking_enabled else 'OFF'}")
        print(f"   🔒 Prompt Sanitization: {'ON' if self.config.sanitize_prompts else 'OFF'}")
        print(f"   🐙 Git Integration: Active")
        print()

        # Start clipboard monitor
        self.clipboard.start()

        # Start hotkey listener
        listener = HotkeyListener(
            hotkey_combo=self.config.hotkey,
            callback=self.on_hotkey_triggered,
        )
        listener.start()

        # Print usage tips
        print("🚀 HotWire is running! Press the hotkey in any app.")
        print(f"   Hotkey: {self.config.hotkey}")
        print()
        print("💡 Triggers:")
        print("   • 'hey gpt/claude/gemini/llama/mistral/deepseek/qwen, ...'")
        print("   • '/fix ...' '/code ...' '/email ...' '/sum ...'")
        print("   • 'move files ...' 'organize Downloads ...'")
        print("   • 'hey ai, summarize my git changes'")
        print("   • 'hey ai, write a commit message'")
        print("   • 'hey ai, compare my last 2 clips'")
        print("   • 'hey ai, run daily cleanup'")
        print()

        menu_app = HotWireMenuBar(
            toggle_callback=self.toggle_active,
            cost_tracker=self.cost_tracker,
        )

        try:
            menu_app.run()
        except KeyboardInterrupt:
            print("\n👋 HotWire stopped.")
            self.clipboard.stop()
            listener.stop()


def install_login_item():
    """Install HotWire as a macOS login item."""
    main_path = os.path.abspath(__file__)
    script = f'''
    tell application "System Events"
        make login item at end with properties {{path:"{main_path}", hidden:false}}
    end tell
    '''
    try:
        import subprocess
        subprocess.run(["osascript", "-e", script], check=True)
        print("✅ HotWire added to login items.")
    except Exception as e:
        print(f"❌ Could not add to login items: {e}")


def main():
    parser = argparse.ArgumentParser(description="HotWire — Universal AI Interface")
    parser.add_argument("--install", action="store_true", help="Install as login item")
    args = parser.parse_args()

    if args.install:
        install_login_item()
        return

    app = HotWire()
    app.run()


if __name__ == "__main__":
    main()
