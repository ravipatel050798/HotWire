"""
HotWire — Real-Time Translator
Auto-detect language of AI responses and translate to user's preferred language.
Uses heuristic-based language detection (no external API) + AI-powered translation.
"""

import re
import unicodedata
from typing import Optional, Tuple


# Common words per language for quick detection
# Priority languages: Gujarati, Hindi, English — checked first
LANGUAGE_MARKERS = {
    # ── PRIORITY LANGUAGES ────────────────────────────────
    "gujarati": {
        "words": set(),  # Gujarati uses its own script
        "chars": set(),
        "unicode_blocks": ["GUJARATI"],
    },
    "hindi": {
        "words": set(),  # Hindi uses Devanagari script
        "chars": set(),
        "unicode_blocks": ["DEVANAGARI"],
    },
    # English is the default fallback — no markers needed

    # ── OTHER LANGUAGES ───────────────────────────────────
    "spanish": {
        "words": {"el", "la", "los", "las", "de", "en", "que", "es", "un", "una",
                  "por", "con", "para", "como", "más", "pero", "muy", "también",
                  "yo", "tú", "él", "ella", "nosotros", "están", "tiene", "puede",
                  "hola", "gracias", "bueno", "porque", "cuando", "donde", "este"},
        "chars": set("áéíóúñ¿¡ü"),
    },
    "french": {
        "words": {"le", "la", "les", "de", "des", "un", "une", "et", "est", "en",
                  "que", "qui", "dans", "ce", "il", "je", "ne", "pas", "sur", "pour",
                  "avec", "au", "sont", "mais", "elle", "nous", "vous", "être", "avoir",
                  "très", "tout", "cette", "aussi", "comme", "leur", "fait", "bien"},
        "chars": set("àâçéèêëîïôùûüÿœæ"),
    },
    "german": {
        "words": {"der", "die", "das", "und", "ist", "von", "zu", "den", "mit",
                  "auf", "für", "ein", "eine", "sich", "nicht", "als", "auch", "es",
                  "ich", "wir", "sie", "sind", "hat", "wird", "aber", "nach", "bei",
                  "über", "noch", "kann", "nur", "wenn", "seine", "oder", "werden"},
        "chars": set("äöüß"),
    },
    "portuguese": {
        "words": {"de", "que", "não", "em", "um", "uma", "para", "com", "os", "as",
                  "do", "da", "se", "na", "por", "mais", "ao", "ele", "ela", "são",
                  "como", "mas", "foi", "sua", "seu", "também", "eu", "já", "tem",
                  "muito", "está", "isso", "quando", "onde", "aqui", "bem"},
        "chars": set("ãõáéíóúâêô"),
    },
    "italian": {
        "words": {"il", "la", "di", "che", "è", "un", "una", "in", "per", "non",
                  "con", "sono", "le", "gli", "si", "ha", "ma", "dei", "del",
                  "della", "questo", "anche", "come", "più", "molto", "suo", "sua",
                  "tutti", "essere", "fatto", "quando", "dopo", "ancora"},
        "chars": set("àèéìòù"),
    },
    "chinese": {
        "words": set(),
        "chars": set(),
        "unicode_blocks": ["CJK UNIFIED IDEOGRAPHS"],
    },
    "japanese": {
        "words": set(),
        "chars": set(),
        "unicode_blocks": ["HIRAGANA", "KATAKANA"],
    },
    "korean": {
        "words": set(),
        "chars": set(),
        "unicode_blocks": ["HANGUL"],
    },
    "arabic": {
        "words": set(),
        "chars": set(),
        "unicode_blocks": ["ARABIC"],
    },
    "russian": {
        "words": {"и", "в", "не", "на", "он", "что", "это", "как", "но", "они",
                  "все", "она", "так", "его", "мы", "уже", "да", "из", "за", "нет",
                  "был", "по", "от", "для", "до", "тоже", "может", "только"},
        "chars": set(),
        "unicode_blocks": ["CYRILLIC"],
    },
}


def detect_language(text: str) -> str:
    """
    Detect the language of a text string using heuristic analysis.

    Returns the detected language name (lowercase) or "english" as default.
    """
    if not text or len(text.strip()) < 10:
        return "english"

    text_lower = text.lower()

    # Step 1: Check for non-Latin scripts via Unicode blocks
    # Priority: Gujarati and Hindi checked FIRST
    script_scores = {}
    for char in text:
        try:
            char_name = unicodedata.name(char, "")
            block = char_name.split()[0]
            if block == "GUJARATI":
                script_scores["gujarati"] = script_scores.get("gujarati", 0) + 1
            elif block == "DEVANAGARI":
                script_scores["hindi"] = script_scores.get("hindi", 0) + 1
            elif block == "CJK":
                script_scores["chinese"] = script_scores.get("chinese", 0) + 1
            elif block in ("HIRAGANA", "KATAKANA"):
                script_scores["japanese"] = script_scores.get("japanese", 0) + 1
            elif block == "HANGUL":
                script_scores["korean"] = script_scores.get("korean", 0) + 1
            elif block == "ARABIC":
                script_scores["arabic"] = script_scores.get("arabic", 0) + 1
            elif block == "CYRILLIC":
                script_scores["russian"] = script_scores.get("russian", 0) + 1
        except Exception:
            continue

    if script_scores:
        dominant = max(script_scores, key=script_scores.get)
        if script_scores[dominant] > len(text) * 0.15:
            return dominant

    # Step 2: Check for Latin-script languages via word matching
    words = set(re.findall(r'\b[a-záéíóúñàâçèêëîïôùûüÿœæäöüßãõìò]+\b', text_lower))

    lang_scores = {}
    for lang, markers in LANGUAGE_MARKERS.items():
        if "unicode_blocks" in markers:
            continue  # Already checked above

        # Score = matching words + special character matches
        word_matches = len(words & markers["words"])
        char_matches = sum(1 for c in text_lower if c in markers["chars"])
        lang_scores[lang] = word_matches * 2 + char_matches

    if lang_scores:
        best_lang = max(lang_scores, key=lang_scores.get)
        if lang_scores[best_lang] > 3:
            return best_lang

    return "english"


def should_translate(text: str, preferred_language: str) -> bool:
    """
    Check if a text should be translated to the user's preferred language.

    Args:
        text: The AI response text
        preferred_language: User's preferred language (from config)

    Returns:
        True if the text appears to be in a different language
    """
    if not preferred_language or preferred_language.lower() == "none":
        return False

    detected = detect_language(text)
    return detected.lower() != preferred_language.lower()


async def translate_response(
    text: str,
    target_language: str,
    provider_name: str = "default"
) -> str:
    """
    Translate a text response to the target language using AI.

    Args:
        text: Text to translate
        target_language: Language to translate into
        provider_name: AI provider to use for translation

    Returns:
        Translated text
    """
    from ai_router import route_to_ai

    translation_prompt = (
        f"Translate the following text to {target_language}. "
        f"Preserve all formatting, code blocks, and technical terms. "
        f"Only translate natural language text, do not modify code or commands. "
        f"Return ONLY the translated text, nothing else:\n\n{text}"
    )

    translated = await route_to_ai(
        provider_name, translation_prompt,
        system_prompt="You are a professional translator. Translate accurately while preserving formatting."
    )

    return translated if translated else text


def get_language_emoji(language: str) -> str:
    """Get a flag emoji for a language."""
    flags = {
        "gujarati": "🇮🇳", "hindi": "🇮🇳", "english": "🇺🇸",
        "spanish": "🇪🇸", "french": "🇫🇷",
        "german": "🇩🇪", "portuguese": "🇧🇷", "italian": "🇮🇹",
        "chinese": "🇨🇳", "japanese": "🇯🇵",
        "korean": "🇰🇷", "arabic": "🇸🇦", "russian": "🇷🇺",
    }
    return flags.get(language.lower(), "🌐")
