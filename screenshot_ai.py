"""
HotWire — Screenshot AI
Capture the screen (or a region) and send to a vision-capable AI model for analysis.
Works with any OpenRouter vision model (Gemini, GPT-4o, Claude, etc.)

USAGE (in any app):
    hey ai, what's on my screen?
    hey gemini, analyze my screen
    hey gpt, screenshot this
    /screen explain what you see
"""

import os
import sys
import time
import base64
import tempfile
import subprocess
from typing import Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import get_config


def capture_screen(region: bool = False) -> Tuple[str, str]:
    """
    Capture the screen (or interactive region) and return base64-encoded image.

    Args:
        region: If True, allows user to select a region interactively.

    Returns:
        Tuple of (base64_encoded_png, temp_file_path)
    """
    timestamp = int(time.time())
    temp_path = os.path.join(tempfile.gettempdir(), f"hotwire_screenshot_{timestamp}.png")

    try:
        if region:
            # Interactive region selection — user draws a rectangle
            result = subprocess.run(
                ["screencapture", "-i", "-x", temp_path],
                capture_output=True, timeout=30
            )
        else:
            # Full screen capture (silent, no shutter sound)
            result = subprocess.run(
                ["screencapture", "-x", temp_path],
                capture_output=True, timeout=10
            )

        if not os.path.exists(temp_path):
            return None, None

        # Read and encode to base64
        with open(temp_path, "rb") as f:
            image_data = f.read()

        if len(image_data) < 100:
            return None, None

        b64_image = base64.b64encode(image_data).decode("utf-8")

        # Resize if too large (> 4MB) to stay within API limits
        if len(image_data) > 4 * 1024 * 1024:
            resized_path = temp_path.replace(".png", "_resized.png")
            subprocess.run(
                ["sips", "--resampleWidth", "1920", temp_path, "--out", resized_path],
                capture_output=True, timeout=10
            )
            if os.path.exists(resized_path):
                with open(resized_path, "rb") as f:
                    image_data = f.read()
                b64_image = base64.b64encode(image_data).decode("utf-8")
                os.unlink(resized_path)

        return b64_image, temp_path

    except subprocess.TimeoutExpired:
        print("⏰ Screenshot capture timed out.")
        return None, None
    except Exception as e:
        print(f"❌ Screenshot error: {e}")
        return None, None


async def analyze_screenshot(
    prompt: str = "What do you see on the screen? Describe everything visible.",
    region: bool = False,
    provider_name: str = None
) -> str:
    """
    Capture screen and send to a vision-capable AI model for analysis.

    Args:
        prompt: What to ask about the screenshot
        region: Whether to capture a region vs full screen
        provider_name: Which AI model to use (must support vision)

    Returns:
        AI analysis of the screenshot
    """
    import rich_notify

    rich_notify.notify("HotWire", "Capturing screen...", "screenshot")

    # Capture
    b64_image, temp_path = capture_screen(region=region)
    if not b64_image:
        return "❌ Failed to capture screenshot. Make sure you have screen recording permission."

    try:
        config = get_config()

        # Determine the vision model
        screenshot_model = getattr(config, 'screenshot_model', None) or "google/gemini-2.0-flash-001"

        rich_notify.notify("HotWire", f"Analyzing screenshot with AI...", "thinking")

        # Build the multimodal message (OpenAI-compatible format)
        import openai
        import httpx

        http_client = httpx.AsyncClient(verify=False)
        client = openai.AsyncOpenAI(
            api_key=config.openrouter.api_key,
            base_url="https://openrouter.ai/api/v1",
            http_client=http_client,
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful AI assistant analyzing a screenshot from the user's Mac. "
                    "Describe what you see clearly and concisely. If there are errors, bugs, or "
                    "issues visible, highlight them. If it's code, explain what it does. "
                    "If it's a UI, describe the layout and any notable elements."
                )
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{b64_image}",
                            "detail": "high"
                        }
                    }
                ]
            }
        ]

        response = await client.chat.completions.create(
            model=screenshot_model,
            messages=messages,
            max_tokens=2048,
            temperature=0.3,
            extra_headers={
                "HTTP-Referer": "https://hotwire.local",
                "X-Title": "HotWire Screenshot AI",
            },
        )

        result = response.choices[0].message.content or ""

        if result:
            rich_notify.notify("HotWire", "Screenshot analyzed!", "success")
        else:
            rich_notify.notify("HotWire", "Empty response from vision model.", "error")

        return result

    except Exception as e:
        error_msg = f"❌ Screenshot analysis error: {str(e)}"
        rich_notify.notify("HotWire", error_msg[:100], "error")
        return error_msg

    finally:
        # Clean up temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except Exception:
                pass


def is_screenshot_trigger(text: str) -> bool:
    """Check if the text is a screenshot/screen analysis trigger."""
    import re
    patterns = [
        r"what'?s on my screen",
        r"analyze (?:my )?screen",
        r"screenshot",
        r"screen ?shot",
        r"look at (?:my )?screen",
        r"read (?:my )?screen",
        r"what (?:do you |can you )?see",
        r"what'?s (?:this|that) (?:on (?:my )?screen)?",
        r"^/screen\b",
        r"describe (?:my )?screen",
        r"capture (?:my )?screen",
        r"what error",
        r"what'?s (?:this|the) error",
        r"fix (?:this|the) error on (?:my )?screen",
    ]
    combined = "|".join(patterns)
    return bool(re.search(combined, text, re.IGNORECASE))


def extract_screenshot_prompt(text: str) -> str:
    """Extract the user's question/prompt from a screenshot trigger text."""
    import re
    # Remove trigger keywords to get the actual question
    cleaned = re.sub(
        r"(?:hey\s+\w+\s*,?\s*)?(?:please\s+)?",
        "", text, flags=re.IGNORECASE
    ).strip()

    # If it's just a trigger with no extra context, use default prompt
    if len(cleaned) < 5 or cleaned.lower() in ("screenshot", "screen", "/screen"):
        return "What do you see on this screen? Describe everything visible, including any errors, code, or UI elements."

    return cleaned
