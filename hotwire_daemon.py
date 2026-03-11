#!/usr/bin/env python3
"""
HotWire — Just Type, Get AI

No hotkeys. No shortcuts. Just type naturally:
    hey gemini, explain quantum computing
    hey claude, write a professional email
    hey gpt, fix this code

Press Enter and the AI response appears right there.

START:  Open Terminal → type: hotwire
STOP:   Close Terminal or press Ctrl+C
"""

import sys
import os
import time
import asyncio
import threading
import subprocess
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import Quartz
from Quartz import (
    CGEventTapCreate, kCGSessionEventTap, kCGHeadInsertEventTap,
    CGEventTapEnable, CGEventGetFlags, CGEventGetIntegerValueField,
    CGEventGetType,
    kCGEventKeyDown, kCGEventFlagMaskCommand, kCGEventFlagMaskControl,
    kCGEventFlagMaskShift, kCGEventFlagMaskAlternate,
    kCGKeyboardEventKeycode,
)
from Quartz import CFMachPortCreateRunLoopSource, CFRunLoopGetCurrent, CFRunLoopAddSource, CFRunLoopRun, kCFRunLoopCommonModes
from Cocoa import NSEvent

import pyperclip
from config import get_config
from prompt_parser import parse_prompt
from intent_classifier import classify_intent
from ai_router import route_to_ai
from response_formatter import ResponseFormatter
from app_detector import detect_frontmost_app
from task_engine.executor import TaskExecutor
from history import History
from conversation_memory import ConversationMemory
from sanitizer import sanitize_prompt, get_redaction_summary
from vector_memory import memory_db

# Game-changer features
import rich_notify
from screenshot_ai import is_screenshot_trigger, extract_screenshot_prompt, analyze_screenshot
from translator import should_translate, translate_response, detect_language, get_language_emoji
from style_learner import StyleLearner
from file_analyzer import is_file_analysis_trigger, extract_filepath_from_text, analyze_file

# Nuclear features
from ai_battle import battle, should_battle
from clipboard_intel import ClipboardIntel
from auto_debug import detect_error, auto_debug, is_typed_text_an_error
from web_research import needs_web_research, research

# Keycodes
KC_RETURN = 36
KC_DELETE = 51
KC_ESCAPE = 53
KC_TAB = 48
KC_SPACE = 49
KC_LEFT = 123
KC_RIGHT = 124
KC_UP = 126
KC_DOWN = 125

# Trigger patterns
TRIGGER_PATTERNS = [
    r'hey\s+gemini\b',
    r'hey\s+gpt\b',
    r'hey\s+chatgpt\b',
    r'hey\s+claude\b',
    r'hey\s+openai\b',
    r'hey\s+llama\b',
    r'hey\s+mistral\b',
    r'hey\s+deepseek\b',
    r'hey\s+qwen\b',
    r'hey\s+olmo\b',
    r'hey\s+(?:nano\s+)?banana\b',
    r'hey\s+grok\b',
    r'hey\s+gte\b',
    r'hey\s+e5\b',
    r'hey\s+paraphrase\b',
    r'hey\s+minilm\b',
    r'hey\s+ai\b',
    r'hey\s+router\b',
    r'^/fix\b',
    r'^/code\b',
    r'^/sum\b',
    r'^/email\b',
    r'^/explain\b',
    r'^/translate\b',
    r'^/screen\b',
    r'what\'?s on my screen',
    r'screenshot',
    r'analyze .+\..{1,5}',
    r'summarize .+\..{1,5}',
    r'review .+\..{1,5}',
    r'^/search\b',
    r'^/web\b',
    r'^/research\b',
    r'\bsearch for\b',
    r'\blook up\b',
    r'\blatest\b.*\bnews\b',
]
TRIGGER_RE = re.compile('|'.join(TRIGGER_PATTERNS), re.IGNORECASE)

# Global state
typing_buffer = ""
is_processing = False
is_active = True  # Toggle with 'stop hotwire' / 'start hotwire'
current_active_model = None  # Remembers last used model (e.g. 'claude')
config = None
history = None
memory = None
style_engine = None
voice = None
clip_intel = None


def show_notification(title, message):
    """Show macOS notification."""
    try:
        msg = message.replace('"', '\\"').replace("'", "\u2019")[:150]
        subprocess.run(
            ["osascript", "-e", f'display notification "{msg}" with title "{title}" sound name "Glass"'],
            capture_output=True, timeout=3
        )
    except Exception:
        pass


def keycode_to_char(keycode, flags):
    """Convert macOS keycode to character."""
    # Basic alphanumeric mapping
    KEYMAP = {
        0: 'a', 1: 's', 2: 'd', 3: 'f', 4: 'h', 5: 'g', 6: 'z', 7: 'x',
        8: 'c', 9: 'v', 11: 'b', 12: 'q', 13: 'w', 14: 'e', 15: 'r',
        16: 'y', 17: 't', 18: '1', 19: '2', 20: '3', 21: '4', 22: '6',
        23: '5', 24: '=', 25: '9', 26: '7', 27: '-', 28: '8', 29: '0',
        30: ']', 31: 'o', 32: 'u', 33: '[', 34: 'i', 35: 'p', 37: 'l',
        38: 'j', 39: "'", 40: 'k', 41: ';', 42: '\\', 43: ',', 44: '/',
        45: 'n', 46: 'm', 47: '.', 50: '`',
    }
    char = KEYMAP.get(keycode, None)
    if char and bool(flags & kCGEventFlagMaskShift):
        char = char.upper()
    return char


def log_debug(msg):
    with open('/tmp/hotwire.log', 'a') as f:
        f.write(f"{time.strftime('%H:%M:%S')} - {msg}\n")
    print(msg)

def event_callback(proxy, event_type, event, refcon):
    """Monitor all keystrokes, detect AI triggers, intercept on Enter."""
    global typing_buffer, is_processing, is_active, current_active_model

    if event_type != kCGEventKeyDown:
        return event

    keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode)
    flags = CGEventGetFlags(event)

    # Skip if any command/ctrl modifier is held (those are shortcuts, not typing)
    cmd = bool(flags & kCGEventFlagMaskCommand)
    ctrl = bool(flags & kCGEventFlagMaskControl)
    if cmd or ctrl:
        return event

    # Handle special keys
    if keycode == KC_RETURN:
        # Enter pressed — check if buffer has a trigger
        buf = typing_buffer.strip()
        typing_buffer = ""

        if buf:
            log_debug(f"⌨️  Buffer: '{buf}'")

        # Check for start/stop commands
        # Allow it to be the only thing on the line, ignoring trailing spaces or punctuation
        import re
        if re.match(r'^\s*stop\s+hotwire\s*[.!?,]*\s*$', buf, re.IGNORECASE):
            is_active = False
            current_active_model = None
            rich_notify.notify("HotWire", "Sleeping... Type 'start hotwire' to wake up.", "stop")
            print("⏸️  PAUSED — type 'start hotwire' to resume")
            threading.Thread(target=_cleanup_command, args=(buf,), daemon=True).start()
            return None

        if re.match(r'^\s*start\s+hotwire\s*[.!?,]*\s*$', buf, re.IGNORECASE):
            is_active = True
            current_active_model = None
            rich_notify.notify("HotWire", "Awake! Type 'hey gemini/claude/gpt, ...' to use AI.", "start")
            print("✅ ACTIVE — listening for AI triggers!")
            threading.Thread(target=_cleanup_command, args=(buf,), daemon=True).start()
            return None

        # ── SIRI-LIKE WAKE: "hey hotwire" works even when sleeping ──
        # Catches: "hey hotwire", "hello hotwire", "hey wire", "hello wire"
        hotwire_wake = re.match(
            r'^\s*(?:hey|hello|hi)\s+(?:hot\s*wire|wire)\s*[,.]?\s*(.*)',
            buf, re.IGNORECASE
        )
        if hotwire_wake:
            # Auto-activate if sleeping
            if not is_active:
                is_active = True
                rich_notify.notify("HotWire", "I'm here! Processing your request...", "wake")
                print("✅ WOKE UP via 'hey hotwire' — Siri-style!")

            follow_up = hotwire_wake.group(1).strip()
            if follow_up and not is_processing:
                # They said "hey hotwire, <command>" — route to default AI
                full_prompt = f"hey ai, {follow_up}"
                is_processing = True
                print(f"🎯 HotWire wake + command: '{follow_up[:60]}'")
                thread = threading.Thread(target=process_trigger, args=(full_prompt,), daemon=True)
                thread.start()
                return None  # Swallow the Enter
            elif not follow_up:
                # Just "hey hotwire" with no command — activate and acknowledge
                rich_notify.notify("HotWire", "Listening! What can I help with?", "wake")
                print("👂 HotWire is awake and listening!")
                threading.Thread(target=_cleanup_command, args=(buf,), daemon=True).start()
                return None

        if not is_active:
            return event  # Sleeping, ignore everything

        # Determine if we should process
        should_process = False
        
        # 1. Did they type an explicit trigger? (e.g. "hey claude")
        if buf and TRIGGER_RE.search(buf):
            should_process = True
            # Update the active model based on what they asked for
            from prompt_parser import extract_provider_name
            extracted = extract_provider_name(buf)
            if extracted:
                current_active_model = extracted
                print(f"🔄 Switched active model to: {current_active_model}")

        # 2. Or do we have a currently active model from a previous question?
        elif buf and current_active_model is not None:
            should_process = True
            # Prepend the trigger so the parser routes it correctly later
            buf = f"hey {current_active_model}, {buf}"
            print(f"🔄 Auto-routing to active model ({current_active_model})")

        if should_process and not is_processing:
            is_processing = True
            print(f"🎯 Trigger detected! Processing...")
            # Process in background
            thread = threading.Thread(target=process_trigger, args=(buf,), daemon=True)
            thread.start()
            return None  # Swallow the Enter key

        return event  # Normal Enter

    elif keycode == KC_DELETE:
        # Backspace — remove last char from buffer
        if typing_buffer:
            typing_buffer = typing_buffer[:-1]
        return event

    elif keycode == KC_ESCAPE:
        typing_buffer = ""
        return event

    elif keycode == KC_SPACE:
        typing_buffer += " "
        return event

    elif keycode == KC_TAB or keycode in (KC_LEFT, KC_RIGHT, KC_UP, KC_DOWN):
        # Navigation keys reset buffer
        typing_buffer = ""
        return event

    else:
        # Regular character
        char = keycode_to_char(keycode, flags)
        if char:
            typing_buffer += char

    # Keep buffer manageable
    if len(typing_buffer) > 500:
        typing_buffer = typing_buffer[-300:]

    return event


def _cleanup_command(typed_text):
    """Background task to remove the start/stop command from the user's screen."""
    time.sleep(0.1)
    _select_typed_line(typed_text)
    time.sleep(0.1)
    # Simulate Delete (Backspace) key (code 51)
    _simulate_key_code(51)

def process_trigger(typed_text):
    """Process the typed AI trigger."""
    global is_processing

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_process(typed_text))
        loop.close()
    except Exception as e:
        rich_notify.notify("HotWire", f"{str(e)[:100]}", "error")
        print(f"❌ Error: {e}")
    finally:
        is_processing = False


def _extract_and_copy_image(text: str) -> tuple[str, bool]:
    """
    Look for a Markdown image URL or a direct image URL in text.
    If found, download it, set to macOS clipboard as image data,
    and return (cleaned_text, True). Otherwise return (text, False).
    """
    import re
    import urllib.request
    import os
    import tempfile
    
    # Check for markdown image format: ![any](url)
    # Note: Added '?' to make the regex less greedy
    match = re.search(r'!\[.*?\]\((https?://[^\)]+)\)', text)
    if not match:
        # Fallback: check for bare URL ending in image extensions
        match = re.search(r'(https?://[^\s]+\.(?:png|jpe?g|gif|webp))', text, re.IGNORECASE)
        if not match:
            return text, False
            
    img_url = match.group(1).replace(" ", "%20")
    
    try:
        import ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        
        # Save permanently to Downloads so browsers can access the real file path
        downloads_dir = os.path.expanduser("~/Downloads/HotWire_Images")
        os.makedirs(downloads_dir, exist_ok=True)
        
        import time
        timestamp = int(time.time())
        temp_raw_path = os.path.join(tempfile.gettempdir(), f"hotwire_raw_{timestamp}.tmp")
        final_png_path = os.path.join(downloads_dir, f"AI_Image_{timestamp}.png")
        
        req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=45, context=ctx) as response, open(temp_raw_path, 'wb') as out_file:
            out_file.write(response.read())
            
        # Forcibly convert to PNG just in case it's a weird WebP, but save to the visible Downloads folder
        subprocess.run(["sips", "-s", "format", "png", temp_raw_path, "--out", final_png_path], capture_output=True)
        
        # Use AppleScript to set clipboard to the PHYSICAL FILE REFERENCE.
        # This makes pasting in Gmail / Chrome act exactly like a Drag & Drop file attachment!
        script = f'set the clipboard to POSIX file "{final_png_path}"'
        subprocess.run(["osascript", "-e", script], capture_output=True)
        
        clean_text = text.replace(match.group(0), "").strip()
        return clean_text, True
    except Exception as e:
        print(f"Error extracting image: {e}")
        
    return text, False


def _voice_trigger(typed_text):
    """Handle voice commands by routing them through the normal processing pipeline."""
    global is_processing
    if is_processing:
        return
    is_processing = True
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_process(typed_text))
        loop.close()
    except Exception as e:
        rich_notify.notify("HotWire", f"{str(e)[:100]}", "error")
    finally:
        is_processing = False


async def _process(typed_text):
    """Full AI pipeline from typed text — now with game-changer features."""
    global config, history, memory, style_engine

    print(f"\n{'='*50}")
    print(f"📝 Detected: {typed_text[:80]}")

    # Detect app
    app_info = detect_frontmost_app()
    print(f"📱 App: {app_info.name}")

    # Parse prompt
    provider_name, clean_prompt = parse_prompt(typed_text)
    if not clean_prompt:
        rich_notify.notify("HotWire", "Empty prompt.", "warning")
        return

    # ── SCREENSHOT AI ──────────────────────────────────────
    if is_screenshot_trigger(clean_prompt):
        print("📸 Screenshot AI triggered!")
        screenshot_prompt = extract_screenshot_prompt(clean_prompt)
        result = await analyze_screenshot(prompt=screenshot_prompt, provider_name=provider_name)
        _select_typed_line(typed_text)
        time.sleep(0.1)
        pyperclip.copy(result)
        _simulate_key("v", cmd=True)
        history.add_entry(
            intent_type="screenshot", prompt=clean_prompt,
            response=result[:500], provider=provider_name, app_name=app_info.name,
        )
        if style_engine and config.learning_mode:
            style_engine.add_sample(clean_prompt, "general")
        return

    # ── FILE ANALYSIS ──────────────────────────────────────
    if is_file_analysis_trigger(clean_prompt):
        filepath = extract_filepath_from_text(clean_prompt)
        if filepath:
            print(f"📂 File analysis triggered: {filepath}")
            result = await analyze_file(filepath, custom_prompt=clean_prompt)
            _select_typed_line(typed_text)
            time.sleep(0.1)
            pyperclip.copy(result)
            _simulate_key("v", cmd=True)
            rich_notify.notify("HotWire", f"File analyzed!", "success")
            history.add_entry(
                intent_type="file_analysis", prompt=clean_prompt,
                response=result[:500], provider=provider_name, app_name=app_info.name,
            )
            return

    # Show which model is being used
    model_id = config.openrouter.model_map.get(provider_name, "unknown")
    print(f"🎯 Provider: {provider_name} → Model: {model_id}")
    print(f"💬 Prompt: {clean_prompt[:60]}")
    rich_notify.notify("HotWire", f"Asking {provider_name}...", "thinking")

    # Classify intent
    intent = classify_intent(clean_prompt)

    # ── AUTO-DEBUG DETECTIVE ──────────────────────────────
    # Check if the user is pasting an error (even without asking for help)
    if is_typed_text_an_error(clean_prompt) and config.auto_debug:
        is_error, lang, confidence, _ = detect_error(clean_prompt)
        if is_error and confidence >= 0.70:
            print(f"🐛 Auto-Debug: {lang} error detected (confidence: {confidence:.0%})")
            rich_notify.notify("HotWire", f"Error detected! Auto-debugging...", "thinking")
            debug_result = await auto_debug(clean_prompt)
            if debug_result:
                _select_typed_line(typed_text)
                time.sleep(0.1)
                pyperclip.copy(debug_result)
                _simulate_key("v", cmd=True)
                rich_notify.notify("HotWire", "Fix found!", "success")
                history.add_entry(
                    intent_type="auto_debug", prompt=clean_prompt,
                    response=debug_result[:500], app_name=app_info.name,
                )
                return

    if intent.is_local_task:
        rich_notify.notify("HotWire", f"{intent.action}...", "thinking")
        executor = TaskExecutor()
        result = executor.execute(intent.action, intent.params)
        rich_notify.notify("HotWire", result[:200], "success")
        history.add_entry(
            intent_type="local_task", prompt=clean_prompt,
            response=result, app_name=app_info.name, action=intent.action,
        )
        # Select the typed line and replace with result
        _select_typed_line(typed_text)
        time.sleep(0.1)
        pyperclip.copy(result)
        _simulate_key("v", cmd=True)
    else:
        # AI Q&A
        formatter = ResponseFormatter(app_info)
        context_hint = formatter.get_system_prompt_hint()

        # ── LEARNING MODE — inject style profile ──────────
        if style_engine and config.learning_mode:
            # Determine category from intent
            category = "general"
            if "/email" in typed_text.lower():
                category = "email"
            elif "/code" in typed_text.lower():
                category = "code"
            style_prompt = style_engine.get_style_prompt(category)
            if style_prompt:
                context_hint += f"\n\n{style_prompt}"
                print("🧠 Style profile injected into system prompt")

        # Conversation memory
        mem_ctx = memory.get_context(app_info.bundle_id)
        if mem_ctx:
            context_hint += f"\n\n{mem_ctx}"

        # Sanitize
        sanitized = clean_prompt
        if config.sanitize_prompts:
            sanitized, _ = sanitize_prompt(clean_prompt)
            
        # ── ALWAYS-ON SEMANTIC MEMORY ──────────────────────────
        # Always search past conversations for relevant context
        # (like how you'd naturally remember related past discussions)
        recall_triggers = ["remember", "recall", "last time", "previously",
                          "last week", "last month", "yesterday", "did we",
                          "we talked", "earlier", "before"]
        is_explicit_recall = any(trigger in clean_prompt.lower() for trigger in recall_triggers)

        # Explicit recall = deeper search (5 results, lower threshold)
        # Normal query = light context (2 results, higher relevance threshold)
        top_k = 5 if is_explicit_recall else 2
        min_score = 0.2 if is_explicit_recall else 0.35

        semantic_results = memory_db.search(clean_prompt, top_k=top_k)
        # Filter by minimum relevance score
        relevant_memories = [r for r in semantic_results if r.get("score", 0) >= min_score] if semantic_results else []

        if relevant_memories:
            if is_explicit_recall:
                context_hint += "\n\n[SYSTEM NOTE: The user is asking about past conversations. Here are the most relevant memories from the vector database:]\n"
                print(f"🔍 Explicit memory recall: {len(relevant_memories)} memories found")
            else:
                context_hint += "\n\n[SYSTEM NOTE: Here is relevant context from the user's past conversations. Use this to personalize your response and provide continuity:]\n"
                print(f"🧠 Auto-context: {len(relevant_memories)} relevant past conversations found")

            for i, res in enumerate(relevant_memories):
                score = res.get('score', 0)
                context_hint += f"\n--- Past Conversation {i+1} (relevance: {score:.0%}) ---\n"
                context_hint += f"User asked: {res['prompt']}\nAI responded: {res['response'][:300]}...\n"

            print(f"🧠 Injected {len(relevant_memories)} memories into context")

        # ── LIVE WEB RESEARCH — auto-search when needed ─────
        if config.web_research and needs_web_research(clean_prompt):
            print("🌐 Live Web Research triggered!")
            web_context = await research(clean_prompt)
            if web_context:
                context_hint += f"\n\n[LIVE WEB DATA — use this to answer with current information:]\n{web_context}"
                print(f"🌐 Injected {len(web_context)} chars of web research")

        response = await route_to_ai(
            provider_name, sanitized,
            context="", system_prompt=context_hint,
        )

        # ── BATTLE MODE — race multiple models if generic trigger ──
        if should_battle(provider_name) and config.battle_mode:
            battle_result = await battle(
                prompt=sanitized,
                system_prompt=context_hint,
                api_key=config.openrouter.api_key,
            )
            # Use the battle formatted output instead
            if battle_result and battle_result.get("winner"):
                response = battle_result["formatted"]
                print(f"⚔️ Battle winner: {battle_result['winner']['model']}")
            # If battle failed, fall through to the single-model response above

        if not response:
            rich_notify.notify("HotWire", "Empty AI response.", "error")
            return

        print(f"🤖 Response ({len(response)} chars): {response[:80]}...")

        # ── REAL-TIME TRANSLATE ────────────────────────────
        if config.auto_translate and config.preferred_language.lower() != "english":
            if should_translate(response, config.preferred_language):
                detected_lang = detect_language(response)
                emoji = get_language_emoji(config.preferred_language)
                rich_notify.notify("HotWire", f"Translating to {config.preferred_language}...", "translate")
                response = await translate_response(response, config.preferred_language, provider_name)
                print(f"{emoji} Translated from {detected_lang} to {config.preferred_language}")

        # Store in transient memory
        memory.add_exchange(app_info.bundle_id, clean_prompt, response, provider_name)
        
        # Store permanently in Omniscient Semantic Memory math index
        memory_db.add_memory_async(clean_prompt, response)

        # ── LEARNING MODE — learn from this exchange ──────
        if style_engine and config.learning_mode:
            style_engine.add_sample(clean_prompt, "general")

        # Format for the active app
        formatted = formatter.format(response)

        # Select the typed line and replace with AI response
        _select_typed_line(typed_text)
        time.sleep(0.1)
        
        # Check for images and inject them
        if not app_info.is_terminal:
            _, has_image = _extract_and_copy_image(formatted)
            if has_image:
                print("📸 Found image! Injecting picture into app...")
                time.sleep(0.3)
                _simulate_key("v", cmd=True)
                time.sleep(0.8)
            else:
                pyperclip.copy(formatted)
                time.sleep(0.1)
                _simulate_key("v", cmd=True)
        else:
            pyperclip.copy(formatted)
            time.sleep(0.1)
            _simulate_key("v", cmd=True)

        rich_notify.notify("HotWire", f"{provider_name.capitalize()} responded!", "success")

        # ── VOICE TTS — read response aloud if voice is active ──
        if voice and config.voice_tts_enabled:
            voice.speak_response(response)

        history.add_entry(
            intent_type="qa", prompt=clean_prompt,
            response=response[:500], provider=provider_name,
            app_name=app_info.name,
        )

    print(f"✅ Done!")


def _select_typed_line(typed_text):
    """Select the line that was just typed so we can replace it."""
    # Use a single AppleScript to select the entire current line
    # ⌘+Shift+Left selects from cursor to beginning of line
    script = '''
    tell application "System Events"
        -- Select from cursor to beginning of line (one command)
        key code 123 using {command down, shift down}
        delay 0.1
    end tell
    '''
    subprocess.run(["osascript", "-e", script], capture_output=True, timeout=3)
    time.sleep(0.1)


def _simulate_key(key_char, cmd=False, ctrl=False, shift=False):
    """Simulate a keypress using AppleScript."""
    modifiers = []
    if cmd:
        modifiers.append("command down")
    if ctrl:
        modifiers.append("control down")
    if shift:
        modifiers.append("shift down")

    modifier_str = ", ".join(modifiers)
    if modifier_str:
        script = f'tell application "System Events" to keystroke "{key_char}" using {{{modifier_str}}}'
    else:
        script = f'tell application "System Events" to keystroke "{key_char}"'

    subprocess.run(["osascript", "-e", script], capture_output=True, timeout=3)


def _simulate_key_code(keycode, cmd=False, shift=False):
    """Simulate a key code press."""
    modifiers = []
    if cmd:
        modifiers.append("command down")
    if shift:
        modifiers.append("shift down")

    modifier_str = ", ".join(modifiers)
    if modifier_str:
        script = f'tell application "System Events" to key code {keycode} using {{{modifier_str}}}'
    else:
        script = f'tell application "System Events" to key code {keycode}'

    subprocess.run(["osascript", "-e", script], capture_output=True, timeout=3)


def check_accessibility():
    """Check Accessibility permission by trying to create a CGEventTap."""
    tap = CGEventTapCreate(
        kCGSessionEventTap, kCGHeadInsertEventTap, 0,
        (1 << kCGEventKeyDown), lambda *a: a[2], None,
    )
    return tap is not None


def main():
    global config, history, memory, style_engine, voice

    print()
    print("  ╔═══════════════════════════════════════════╗")
    print("  ║  ⚡ HOTWIRE — Universal AI Interface       ║")
    print("  ║  Just type. It works everywhere.           ║")
    print("  ╠═══════════════════════════════════════════╣")
    print("  ║  📸 Screenshot AI  │  🎙️  Voice Mode      ║")
    print("  ║  🌐 Auto-Translate │  📂 File Analyzer    ║")
    print("  ║  🧠 Learning Mode  │  🔔 Rich Notify      ║")
    print("  ║  ⚔️  Battle Mode   │  🧲 Clipboard Intel  ║")
    print("  ║  🐛 Auto-Debug     │                      ║")
    print("  ╚═══════════════════════════════════════════╝")
    print()

    # Load config
    config = get_config()
    history = History()
    memory = ConversationMemory(
        max_exchanges=config.memory_max_exchanges,
        inactivity_timeout=config.memory_timeout_minutes * 60,
    )

    # ── Initialize Rich Notifications ─────────────────────
    rich_notify.configure(
        sounds_enabled=config.notification_sounds,
        volume=config.notification_volume,
    )

    # ── Initialize Style Learner ──────────────────────────
    if config.learning_mode:
        style_engine = StyleLearner()
        sample_count = style_engine.profile.get("total_samples", 0)
        print(f"  🧠 Learning Mode: ON ({sample_count} samples learned)")
    else:
        print("  🧠 Learning Mode: OFF")

    # ── Initialize Voice Engine ───────────────────────────
    if config.voice_enabled:
        try:
            from voice_engine import VoiceEngine
            voice = VoiceEngine(
                on_command=lambda text: _voice_trigger(text),
                tts_enabled=config.voice_tts_enabled,
                tts_voice=config.voice_tts_voice,
            )
            voice.start_listening()
        except Exception as e:
            print(f"  ⚠️  Voice Mode failed: {e}")
            print("  💡 Install: pip install SpeechRecognition pyaudio")
    else:
        print("  🎙️  Voice Mode: OFF (enable in ~/.hotwire/config.yaml)")

    # ── Initialize Clipboard Intelligence ─────────────────
    if config.clipboard_intel:
        def _on_clip_insight(content_type, preview, insight):
            rich_notify.notify("HotWire", f"🧲 {content_type}: insight ready", "file")

        clip_intel = ClipboardIntel(on_insight=_on_clip_insight)
        clip_intel.start()
    else:
        print("  🧲 Clipboard Intel: OFF")

    print(f"  ⚔️  Battle Mode: {'ON' if config.battle_mode else 'OFF'}")
    print(f"  🐛 Auto-Debug: {'ON' if config.auto_debug else 'OFF'}")

    # Check permission
    if not check_accessibility():
        print("  ❌ Accessibility permission needed!")
        print()
        print("  Go to: System Settings → Privacy & Security → Accessibility")
        print("  Add Terminal → Toggle ON → Restart Terminal")
        print()
        subprocess.run(["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"], capture_output=True)
        sys.exit(1)

    has_key = bool(config.openrouter.api_key)
    print(f"  🌐 OpenRouter: {'✅ Connected' if has_key else '❌ No API key'}")
    if config.auto_translate and config.preferred_language != "english":
        print(f"  🌐 Auto-Translate: ON → {config.preferred_language}")
    print()
    print("  ✅ READY! Type in any app:")
    print()
    print("  💬 AI Questions:")
    print("     hey gemini, explain quantum computing")
    print("     hey claude, write a professional email")
    print("     hey gpt, fix this SQL query")
    print()
    print("  📸 Screenshot AI:")
    print("     hey ai, what's on my screen?")
    print("     hey gemini, what's this error?")
    print()
    print("  📂 File Analysis:")
    print("     hey ai, analyze ~/Downloads/report.pdf")
    print("     hey claude, review ~/code/main.py")
    print()
    print("  ⚡ Shortcuts:")
    print("     /fix this text has errrors")
    print("     /code fizzbuzz in python")
    print("     /email reschedule the meeting")
    print("     /screen explain this error")
    print()
    print("  Just type → press Enter → get response! ✨")
    print("  Press Ctrl+C to stop.")
    print()

    # Create event tap
    tap = CGEventTapCreate(
        kCGSessionEventTap, kCGHeadInsertEventTap,
        0, (1 << kCGEventKeyDown),
        event_callback, None,
    )

    if tap is None:
        print("  ❌ Failed to create event tap.")
        sys.exit(1)

    source = CFMachPortCreateRunLoopSource(None, tap, 0)
    CFRunLoopAddSource(CFRunLoopGetCurrent(), source, kCFRunLoopCommonModes)
    CGEventTapEnable(tap, True)

    rich_notify.notify("HotWire", "Ready! Type 'hey ai, ...' anywhere.", "start")
    print("  🎹 Listening... type 'hey gemini, ...' anywhere!")
    print()

    try:
        CFRunLoopRun()
    except KeyboardInterrupt:
        rich_notify.notify("HotWire", "Stopped.", "stop")
        print("\n  👋 HotWire stopped.")


if __name__ == "__main__":
    main()
