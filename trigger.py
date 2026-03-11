#!/usr/bin/env python3
"""
Trigger script for HotWire — called by macOS keyboard shortcut.
This runs the AI pipeline once and exits.
"""
import sys
import os
import asyncio

sys.path.insert(0, "/Users/ravipatel/.gemini/antigravity/scratch/HotWire")
os.chdir("/Users/ravipatel/.gemini/antigravity/scratch/HotWire")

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
    print(f"📱 Active app: {app_info}")

    # Step 2: Capture text
    raw_text = text_capture.capture(app_info)
    if not raw_text or not raw_text.strip():
        show_notification("HotWire", "📭 No text selected. Select text first, then press the shortcut.")
        return

    print(f"📝 Captured: {raw_text[:80]}...")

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
        history.add_entry(intent_type="workflow", prompt=clean_prompt, response=result, app_name=app_info.name, action=f"workflow:{wf_name}")
        return

    # Step 4: Classify intent
    intent = classify_intent(clean_prompt)
    print(f"🧠 Intent: {intent}")

    if intent.is_local_task:
        show_notification("HotWire", f"⚙️ Executing: {intent.action}...")
        result = task_executor.execute(intent.action, intent.params)
        show_notification("HotWire", result[:200])
        history.add_entry(intent_type="local_task", prompt=clean_prompt, response=result, app_name=app_info.name, action=intent.action)
        if result and config.response_mode == "append":
            formatter = ResponseFormatter(app_info)
            text_injector.inject(formatter.format(result), app_info, config.response_mode)
    else:
        show_notification("HotWire", f"🤖 Asking {provider_name}...")
        formatter = ResponseFormatter(app_info)
        context_hint = formatter.get_system_prompt_hint()
        memory_context = memory.get_context(app_info.bundle_id)
        if memory_context:
            context_hint += f"\n\n{memory_context}"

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
        show_notification("HotWire", f"✅ {provider_name.capitalize()} response injected!")
        history.add_entry(intent_type="qa", prompt=clean_prompt, response=response[:500], provider=provider_name, app_name=app_info.name)

if __name__ == "__main__":
    asyncio.run(run())
