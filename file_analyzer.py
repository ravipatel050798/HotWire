"""
HotWire — File Analyzer
Analyze dropped/selected files (PDF, images, text, code) using AI.
Supports PDFs, images, text files, code files, and more.

USAGE (in any app):
    hey ai, analyze ~/Downloads/report.pdf
    hey gemini, summarize this document ~/Desktop/notes.txt
    hey claude, review ~/code/main.py
"""

import os
import sys
import base64
import mimetypes
from typing import Optional, Tuple
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# Supported file categories
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h",
    ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala", ".r",
    ".sql", ".html", ".css", ".scss", ".sass", ".less",
    ".sh", ".bash", ".zsh", ".fish", ".yaml", ".yml", ".toml", ".json",
    ".xml", ".md", ".rst", ".tex", ".lua", ".dart", ".vue", ".svelte",
}

TEXT_EXTENSIONS = {
    ".txt", ".log", ".csv", ".tsv", ".env", ".ini", ".cfg", ".conf",
    ".properties", ".gitignore", ".dockerignore", ".editorconfig",
}

IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff", ".heic",
}


def get_file_category(filepath: str) -> str:
    """Determine the category of a file based on its extension."""
    ext = Path(filepath).suffix.lower()

    if ext == ".pdf":
        return "pdf"
    elif ext in IMAGE_EXTENSIONS:
        return "image"
    elif ext in CODE_EXTENSIONS:
        return "code"
    elif ext in TEXT_EXTENSIONS:
        return "text"
    else:
        # Try to determine by MIME type
        mime, _ = mimetypes.guess_type(filepath)
        if mime:
            if mime.startswith("image/"):
                return "image"
            elif mime.startswith("text/"):
                return "text"
        return "unknown"


async def analyze_file(filepath: str, custom_prompt: str = None) -> str:
    """
    Analyze a file and return AI-generated insights.

    Args:
        filepath: Path to the file to analyze.
        custom_prompt: Optional custom prompt/question about the file.

    Returns:
        AI analysis of the file contents.
    """
    import rich_notify

    filepath = os.path.expanduser(filepath)

    if not os.path.exists(filepath):
        return f"❌ File not found: {filepath}"

    filename = os.path.basename(filepath)
    file_size = os.path.getsize(filepath)
    category = get_file_category(filepath)

    rich_notify.notify("HotWire", f"Analyzing {filename}...", "file")

    if file_size > 10 * 1024 * 1024:  # 10MB limit
        return f"❌ File too large ({file_size / 1024 / 1024:.1f}MB). Max 10MB."

    try:
        if category == "pdf":
            return await _analyze_pdf(filepath, custom_prompt)
        elif category == "image":
            return await _analyze_image(filepath, custom_prompt)
        elif category == "code":
            return await _analyze_code(filepath, custom_prompt)
        elif category == "text":
            return await _analyze_text(filepath, custom_prompt)
        else:
            # Try as text, fallback to binary description
            try:
                content = Path(filepath).read_text(errors="replace")[:5000]
                return await _send_to_ai(
                    f"Analyze this file ({filename}):\n\n{content}",
                    custom_prompt
                )
            except Exception:
                return f"❌ Cannot analyze binary file: {filename}"

    except Exception as e:
        rich_notify.notify("HotWire", f"Error analyzing file: {str(e)[:80]}", "error")
        return f"❌ Error analyzing {filename}: {str(e)}"


async def _analyze_pdf(filepath: str, custom_prompt: str = None) -> str:
    """Extract text from PDF and analyze."""
    text = ""

    # Try pdfplumber first (best quality)
    try:
        import pdfplumber
        with pdfplumber.open(filepath) as pdf:
            pages = []
            for i, page in enumerate(pdf.pages[:20]):  # Limit to 20 pages
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(f"--- Page {i+1} ---\n{page_text}")
            text = "\n\n".join(pages)
    except ImportError:
        pass

    # Fallback: try PyPDF2
    if not text:
        try:
            import PyPDF2
            with open(filepath, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                pages = []
                for i, page in enumerate(reader.pages[:20]):
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        pages.append(f"--- Page {i+1} ---\n{page_text}")
                text = "\n\n".join(pages)
        except ImportError:
            pass

    # Fallback: try macOS textutil for simple text extraction
    if not text:
        try:
            import subprocess
            import tempfile
            txt_path = os.path.join(tempfile.gettempdir(), "hotwire_pdf.txt")
            subprocess.run(
                ["textutil", "-convert", "txt", "-output", txt_path, filepath],
                capture_output=True, timeout=15
            )
            if os.path.exists(txt_path):
                text = Path(txt_path).read_text(errors="replace")[:10000]
                os.unlink(txt_path)
        except Exception:
            pass

    if not text:
        return "❌ Could not extract text from PDF. Try installing: pip install pdfplumber"

    # Truncate for API limits
    text = text[:8000]
    filename = os.path.basename(filepath)

    return await _send_to_ai(
        f"Analyze this PDF document ({filename}, {len(text)} chars extracted):\n\n{text}",
        custom_prompt or "Summarize this document. Highlight key points, conclusions, and important data."
    )


async def _analyze_image(filepath: str, custom_prompt: str = None) -> str:
    """Analyze an image using a vision model."""
    from screenshot_ai import analyze_screenshot
    from config import get_config

    # Read and encode image
    with open(filepath, "rb") as f:
        image_data = f.read()

    b64_image = base64.b64encode(image_data).decode("utf-8")
    filename = os.path.basename(filepath)

    config = get_config()
    screenshot_model = getattr(config, 'screenshot_model', None) or "google/gemini-2.0-flash-001"

    prompt = custom_prompt or f"Describe this image ({filename}) in detail. What do you see?"

    try:
        import openai
        import httpx

        http_client = httpx.AsyncClient(verify=False)
        client = openai.AsyncOpenAI(
            api_key=config.openrouter.api_key,
            base_url="https://openrouter.ai/api/v1",
            http_client=http_client,
        )

        # Determine MIME type
        ext = Path(filepath).suffix.lower()
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".gif": "image/gif", ".webp": "image/webp"}
        mime_type = mime_map.get(ext, "image/png")

        messages = [
            {"role": "system", "content": "You are an expert image analyst. Describe what you see clearly."},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {
                    "url": f"data:{mime_type};base64,{b64_image}",
                    "detail": "high"
                }}
            ]}
        ]

        response = await client.chat.completions.create(
            model=screenshot_model, messages=messages,
            max_tokens=2048, temperature=0.3,
            extra_headers={"HTTP-Referer": "https://hotwire.local", "X-Title": "HotWire File Analyzer"},
        )

        return response.choices[0].message.content or "❌ No analysis returned."

    except Exception as e:
        return f"❌ Image analysis error: {str(e)}"


async def _analyze_code(filepath: str, custom_prompt: str = None) -> str:
    """Analyze a code file."""
    content = Path(filepath).read_text(errors="replace")[:8000]
    filename = os.path.basename(filepath)
    ext = Path(filepath).suffix

    return await _send_to_ai(
        f"Analyze this code file ({filename}):\n\n```{ext.lstrip('.')}\n{content}\n```",
        custom_prompt or (
            "Review this code. Explain what it does, highlight any bugs or issues, "
            "suggest improvements, and rate the code quality (1-10)."
        )
    )


async def _analyze_text(filepath: str, custom_prompt: str = None) -> str:
    """Analyze a text file."""
    content = Path(filepath).read_text(errors="replace")[:8000]
    filename = os.path.basename(filepath)

    return await _send_to_ai(
        f"Analyze this file ({filename}):\n\n{content}",
        custom_prompt or "Summarize this content. Highlight key information and patterns."
    )


async def _send_to_ai(content: str, prompt: str) -> str:
    """Send content to AI for analysis."""
    from ai_router import route_to_ai

    full_prompt = f"{prompt}\n\n{content}"
    response = await route_to_ai("default", full_prompt)
    return response or "❌ No response from AI."


def extract_filepath_from_text(text: str) -> Optional[str]:
    """
    Extract a file path from user's natural language text.

    Examples:
        "analyze ~/Downloads/report.pdf" → ~/Downloads/report.pdf
        "summarize /Users/ravi/doc.txt" → /Users/ravi/doc.txt
        "review main.py" → main.py
    """
    import re

    # Match explicit paths (~/..., /..., ./...)
    match = re.search(r'(~?/[\w./-]+\.\w+)', text)
    if match:
        return match.group(1)

    # Match bare filenames with extensions
    match = re.search(r'\b([\w.-]+\.\w{1,5})\b', text)
    if match:
        potential = match.group(1)
        # Verify it's not a URL or version number
        if not re.match(r'\d+\.\d+', potential) and '.' in potential:
            return potential

    return None


def is_file_analysis_trigger(text: str) -> bool:
    """Check if text is a file analysis trigger."""
    import re
    filepath = extract_filepath_from_text(text)
    if not filepath:
        return False

    patterns = [
        r"analyze", r"summarize", r"review", r"explain",
        r"describe", r"read", r"what'?s in",
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)
