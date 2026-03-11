#!/usr/bin/env python3
"""
Install a macOS Quick Action (Automator Service) that triggers HotWire.
This bypasses pynput's permission issues entirely by using macOS's built-in
keyboard shortcut system.

Usage:
    python3 install_shortcut.py
    
Then assign a keyboard shortcut in:
    System Settings → Keyboard → Keyboard Shortcuts → Services → General → "HotWire AI"
"""

import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).parent.resolve()

WORKFLOW_NAME = "HotWire AI"
SERVICE_DIR = Path.home() / "Library" / "Services"
WORKFLOW_PATH = SERVICE_DIR / f"{WORKFLOW_NAME}.workflow"


def create_service():
    """Create a macOS Automator Quick Action (Service) that calls HotWire."""
    
    # Delete old version if exists
    if WORKFLOW_PATH.exists():
        import shutil
        shutil.rmtree(WORKFLOW_PATH)
    
    # Create workflow structure
    contents_dir = WORKFLOW_PATH / "Contents"
    contents_dir.mkdir(parents=True, exist_ok=True)
    
    # The trigger script that runs when the shortcut is pressed
    trigger_script = PROJECT_DIR / "trigger.py"
    
    # Create the trigger script
    trigger_content = f'''#!/usr/bin/env python3
"""
Trigger script for HotWire — called by macOS keyboard shortcut.
This runs the AI pipeline once and exits.
"""
import sys
import os
import asyncio

sys.path.insert(0, "{PROJECT_DIR}")
os.chdir("{PROJECT_DIR}")

from config import get_config
from hotkey_listener import show_notification
from text_capture import TextCapture
from text_injector import TextInjector
from app_detector import detect_frontmost_app
from prompt_parser import parse_prompt
from intent_classifier import classify_intent
from ai_router import route_to_ai
from response_formatter import ResponseFormatter
from task_engine.executor import TaskExecutor
from history import History
from conversation_memory import ConversationMemory
from sanitizer import sanitize_prompt, get_redaction_summary
from git_helper import GitHelper
from workflow_engine import WorkflowEngine

async def run():
    config = get_config()
    text_capture = TextCapture()
    text_injector = TextInjector()
    task_executor = TaskExecutor()
    history = History()
    memory = ConversationMemory(
        max_exchanges=config.memory_max_exchanges,
        inactivity_timeout=config.memory_timeout_minutes * 60,
    )
    git_helper = GitHelper()
    workflows = WorkflowEngine()

    # Step 1: Detect active app
    app_info = detect_frontmost_app()
    print(f"📱 Active app: {{app_info}}")

    # Step 2: Capture text
    raw_text = text_capture.capture(app_info)
    if not raw_text or not raw_text.strip():
        show_notification("HotWire", "📭 No text selected. Select text first, then press the shortcut.")
        return

    print(f"📝 Captured: {{raw_text[:80]}}...")

    # Step 3: Parse prompt
    provider_name, clean_prompt = parse_prompt(raw_text)
    if not clean_prompt:
        show_notification("HotWire", "📭 Empty prompt.")
        return

    # Git triggers
    lower_prompt = clean_prompt.lower()
    if GitHelper.is_git_trigger(clean_prompt):
        if "commit" in lower_prompt:
            clean_prompt = git_helper.build_commit_prompt()
        elif "status" in lower_prompt:
            result = git_helper.get_status()
            show_notification("HotWire", result[:200])
            formatter = ResponseFormatter(app_info)
            text_injector.inject(formatter.format(result), app_info, config.response_mode)
            return
        else:
            clean_prompt = git_helper.build_summary_prompt()

    # Workflow triggers
    if WorkflowEngine.is_workflow_trigger(clean_prompt):
        wf_name = WorkflowEngine.extract_workflow_name(clean_prompt)
        result = workflows.run_workflow(wf_name)
        show_notification("HotWire", result[:200])
        history.add_entry(intent_type="workflow", prompt=clean_prompt, response=result, app_name=app_info.name, action=f"workflow:{{wf_name}}")
        return

    # Step 4: Classify intent
    intent = classify_intent(clean_prompt)
    print(f"🧠 Intent: {{intent}}")

    if intent.is_local_task:
        show_notification("HotWire", f"⚙️ Executing: {{intent.action}}...")
        result = task_executor.execute(intent.action, intent.params)
        show_notification("HotWire", result[:200])
        history.add_entry(intent_type="local_task", prompt=clean_prompt, response=result, app_name=app_info.name, action=intent.action)
        if result and config.response_mode == "append":
            formatter = ResponseFormatter(app_info)
            text_injector.inject(formatter.format(result), app_info, config.response_mode)
    else:
        show_notification("HotWire", f"🤖 Asking {{provider_name}}...")
        formatter = ResponseFormatter(app_info)
        context_hint = formatter.get_system_prompt_hint()
        memory_context = memory.get_context(app_info.bundle_id)
        if memory_context:
            context_hint += f"\\n\\n{{memory_context}}"

        sanitized_prompt = clean_prompt
        if config.sanitize_prompts:
            sanitized_prompt, redactions = sanitize_prompt(clean_prompt)

        response = await route_to_ai(provider_name, sanitized_prompt, context="", system_prompt=context_hint)
        if not response:
            show_notification("HotWire", "📭 Empty response from AI.")
            return

        memory.add_exchange(app_info.bundle_id, clean_prompt, response)
        formatted = formatter.format(response)
        text_injector.inject(formatted, app_info, config.response_mode)
        show_notification("HotWire", f"✅ {{provider_name.capitalize()}} response injected!")
        history.add_entry(intent_type="qa", prompt=clean_prompt, response=response[:500], provider=provider_name, app_name=app_info.name)

if __name__ == "__main__":
    asyncio.run(run())
'''
    
    with open(trigger_script, "w") as f:
        f.write(trigger_content)
    os.chmod(trigger_script, 0o755)
    print(f"✅ Created trigger script: {trigger_script}")
    
    # Create the Automator workflow document.wflow (plist XML)
    python_path = subprocess.run(["which", "python3"], capture_output=True, text=True).stdout.strip()
    
    wflow_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>AMApplicationBuild</key>
    <string>523</string>
    <key>AMApplicationVersion</key>
    <string>2.10</string>
    <key>AMDocumentVersion</key>
    <string>2</string>
    <key>actions</key>
    <array>
        <dict>
            <key>action</key>
            <dict>
                <key>AMAccepts</key>
                <dict>
                    <key>Container</key>
                    <string>List</string>
                    <key>Optional</key>
                    <true/>
                    <key>Types</key>
                    <array>
                        <string>com.apple.cocoa.string</string>
                    </array>
                </dict>
                <key>AMActionVersion</key>
                <string>2.0.3</string>
                <key>AMApplication</key>
                <array>
                    <string>Automator</string>
                </array>
                <key>AMBundleIdentifier</key>
                <string>com.apple.RunShellScript</string>
                <key>AMCategory</key>
                <array>
                    <string>AMCategoryUtilities</string>
                </array>
                <key>AMIconName</key>
                <string>System</string>
                <key>AMKeywords</key>
                <array>
                    <string>Shell</string>
                    <string>Script</string>
                </array>
                <key>AMName</key>
                <string>Run Shell Script</string>
                <key>AMParameters</key>
                <dict>
                    <key>COMMAND_STRING</key>
                    <string>{python_path} "{trigger_script}" 2&gt;&amp;1 | tee /tmp/hotwire.log</string>
                    <key>inputMethod</key>
                    <integer>0</integer>
                    <key>shell</key>
                    <string>/bin/zsh</string>
                </dict>
                <key>AMProvides</key>
                <dict>
                    <key>Container</key>
                    <string>List</string>
                    <key>Types</key>
                    <array>
                        <string>com.apple.cocoa.string</string>
                    </array>
                </dict>
                <key>AMRequiredResources</key>
                <array/>
                <key>AMTag</key>
                <integer>0</integer>
            </dict>
            <key>bundleIdentifier</key>
            <string>com.apple.RunShellScript</string>
            <key>isViewVisible</key>
            <true/>
            <key>name</key>
            <string>Run Shell Script</string>
            <key>parameters</key>
            <dict>
                <key>COMMAND_STRING</key>
                <string>{python_path} "{trigger_script}" 2&gt;&amp;1 | tee /tmp/hotwire.log</string>
                <key>inputMethod</key>
                <integer>0</integer>
                <key>shell</key>
                <string>/bin/zsh</string>
            </dict>
        </dict>
    </array>
    <key>connectors</key>
    <dict/>
    <key>workflowMetaData</key>
    <dict>
        <key>serviceApplicationBundleID</key>
        <string>com.apple.finder</string>
        <key>serviceApplicationPath</key>
        <string>/System/Library/CoreServices/Finder.app</string>
        <key>serviceInputTypeIdentifier</key>
        <string>com.apple.Automator.nothing</string>
        <key>serviceProcessesInput</key>
        <integer>0</integer>
    </dict>
</dict>
</plist>'''

    wflow_file = contents_dir / "document.wflow"
    with open(wflow_file, "w") as f:
        f.write(wflow_content)
    
    # Create Info.plist
    info_plist = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>NSServices</key>
    <array>
        <dict>
            <key>NSMenuItem</key>
            <dict>
                <key>default</key>
                <string>{WORKFLOW_NAME}</string>
            </dict>
            <key>NSMessage</key>
            <string>runWorkflowAsService</string>
        </dict>
    </array>
</dict>
</plist>'''
    
    with open(contents_dir / "Info.plist", "w") as f:
        f.write(info_plist)
    
    print(f"✅ Created Quick Action: {WORKFLOW_PATH}")
    print()
    print("=" * 55)
    print("  📋 SETUP: Assign a Keyboard Shortcut")
    print("=" * 55)
    print()
    print("  1. Open System Settings → Keyboard → Keyboard Shortcuts")
    print("  2. Click 'Services' (or 'App Shortcuts')")
    print("  3. Expand 'General'")
    print(f"  4. Find '{WORKFLOW_NAME}'")
    print("  5. Click 'Add Shortcut' → press ⌘+Shift+Enter")
    print()
    print("  Done! Now select text in ANY app and press the shortcut. 🚀")


if __name__ == "__main__":
    create_service()
