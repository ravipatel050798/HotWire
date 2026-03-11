"""
HotWire — Style Learner
Learns the user's writing style from their history and injects a style profile
into AI system prompts for personalized, voice-matched responses.

Stores style profiles in ~/.hotwire/style_profile.json
"""

import os
import sys
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import CONFIG_DIR


STYLE_FILE = CONFIG_DIR / "style_profile.json"
SAMPLES_FILE = CONFIG_DIR / "style_samples.json"


class StyleLearner:
    """
    Learns user's writing style from prompt history and explicit samples.
    Generates a style instruction that's injected into AI system prompts
    so responses match the user's natural voice.
    """

    def __init__(self):
        self.profile = self._load_profile()
        self.samples = self._load_samples()

    def _load_profile(self) -> dict:
        """Load existing style profile from disk."""
        try:
            if STYLE_FILE.exists():
                return json.loads(STYLE_FILE.read_text())
        except Exception:
            pass
        return {
            "tone": "neutral",
            "formality": "moderate",
            "avg_sentence_length": 15,
            "vocabulary_level": "moderate",
            "uses_emoji": False,
            "uses_slang": False,
            "prefers_bullets": False,
            "prefers_short": True,
            "common_phrases": [],
            "writing_patterns": [],
            "categories": {},
            "total_samples": 0,
        }

    def _load_samples(self) -> list:
        """Load writing samples."""
        try:
            if SAMPLES_FILE.exists():
                return json.loads(SAMPLES_FILE.read_text())
        except Exception:
            pass
        return []

    def _save_profile(self):
        """Save style profile to disk."""
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            STYLE_FILE.write_text(json.dumps(self.profile, indent=2))
        except Exception as e:
            print(f"  ⚠️ Could not save style profile: {e}")

    def _save_samples(self):
        """Save writing samples."""
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            # Keep only the last 200 samples
            if len(self.samples) > 200:
                self.samples = self.samples[-200:]
            SAMPLES_FILE.write_text(json.dumps(self.samples, indent=2))
        except Exception:
            pass

    def add_sample(self, text: str, category: str = "general"):
        """
        Add a writing sample to learn from.

        Args:
            text: The user's written text (prompt, email, message, etc.)
            category: Category of writing (email, code, general, creative)
        """
        if not text or len(text.strip()) < 10:
            return

        self.samples.append({
            "text": text[:500],  # Cap sample length
            "category": category,
        })

        # Re-analyze after every 5 new samples
        if len(self.samples) % 5 == 0:
            self._analyze_all()

        self._save_samples()

    def learn_from_history(self, history_entries: List[dict]):
        """
        Bulk-learn from existing prompt history.

        Args:
            history_entries: List of dicts with 'prompt' and optionally 'intent_type' keys.
        """
        for entry in history_entries:
            prompt = entry.get("prompt", "")
            intent = entry.get("intent_type", "general")
            category = "code" if intent == "code" else "email" if "email" in intent else "general"
            self.add_sample(prompt, category)

        self._analyze_all()

    def _analyze_all(self):
        """Analyze all samples to build the style profile."""
        if not self.samples:
            return

        texts = [s["text"] for s in self.samples]
        all_text = " ".join(texts)

        # --- Tone Analysis ---
        formal_indicators = {"therefore", "furthermore", "however", "consequently",
                             "regarding", "pursuant", "accordingly", "hereby",
                             "sincerely", "respectfully", "dear", "please note"}
        casual_indicators = {"hey", "yeah", "cool", "awesome", "gonna", "wanna",
                             "lol", "btw", "tbh", "imo", "ngl", "fr", "bruh",
                             "haha", "bro", "dude", "sup", "nah", "yep"}

        words_lower = all_text.lower().split()
        word_set = set(words_lower)

        formal_score = len(word_set & formal_indicators)
        casual_score = len(word_set & casual_indicators)

        if casual_score > formal_score * 2:
            self.profile["tone"] = "casual"
            self.profile["formality"] = "informal"
        elif formal_score > casual_score * 2:
            self.profile["tone"] = "formal"
            self.profile["formality"] = "formal"
        else:
            self.profile["tone"] = "balanced"
            self.profile["formality"] = "moderate"

        # --- Sentence Length ---
        sentences = re.split(r'[.!?]+', all_text)
        sentences = [s.strip() for s in sentences if s.strip()]
        if sentences:
            avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
            self.profile["avg_sentence_length"] = round(avg_len, 1)

        # --- Vocabulary Level ---
        unique_words = set(words_lower)
        if len(words_lower) > 0:
            vocab_ratio = len(unique_words) / len(words_lower)
            if vocab_ratio > 0.7:
                self.profile["vocabulary_level"] = "advanced"
            elif vocab_ratio > 0.5:
                self.profile["vocabulary_level"] = "moderate"
            else:
                self.profile["vocabulary_level"] = "simple"

        # --- Emoji Usage ---
        emoji_count = len(re.findall(r'[^\x00-\x7F]', all_text))
        self.profile["uses_emoji"] = emoji_count > len(texts) * 0.3

        # --- Slang ---
        self.profile["uses_slang"] = casual_score > 3

        # --- Formatting Preferences ---
        bullet_count = all_text.count("- ") + all_text.count("• ") + all_text.count("* ")
        self.profile["prefers_bullets"] = bullet_count > len(texts) * 0.2

        short_responses = sum(1 for t in texts if len(t.split()) < 20)
        self.profile["prefers_short"] = short_responses > len(texts) * 0.5

        # --- Common Phrases ---
        # Find 2-3 word phrases that appear frequently
        bigrams = Counter()
        for text in texts:
            words = text.lower().split()
            for i in range(len(words) - 1):
                bigram = f"{words[i]} {words[i+1]}"
                if len(bigram) > 5:  # Skip tiny phrases
                    bigrams[bigram] += 1

        self.profile["common_phrases"] = [
            phrase for phrase, count in bigrams.most_common(10) if count >= 2
        ]

        # --- Writing Patterns ---
        patterns = []
        if any(t.startswith(("Can you", "Could you", "Would you")) for t in texts):
            patterns.append("often_asks_politely")
        if any("!" in t for t in texts):
            patterns.append("uses_exclamation_marks")
        if any(t == t.lower() for t in texts if len(t) > 20):
            patterns.append("often_lowercase")
        if any(re.search(r'\b(I think|In my opinion|IMO)\b', t, re.I) for t in texts):
            patterns.append("expresses_opinions")
        self.profile["writing_patterns"] = patterns

        # --- Category Stats ---
        cat_counts = Counter(s.get("category", "general") for s in self.samples)
        self.profile["categories"] = dict(cat_counts)
        self.profile["total_samples"] = len(self.samples)

        self._save_profile()

    def get_style_prompt(self, category: str = "general") -> str:
        """
        Get a system prompt addition that instructs the AI to match the user's style.

        Args:
            category: The type of response needed (email, code, general, creative)

        Returns:
            A system prompt string to append, or empty string if not enough data.
        """
        if self.profile["total_samples"] < 5:
            return ""  # Not enough data yet

        parts = []
        parts.append("[USER STYLE PREFERENCE — match this writing style:]")

        # Tone
        tone = self.profile["tone"]
        parts.append(f"- Tone: {tone}")

        # Length
        if self.profile["prefers_short"]:
            parts.append("- Keep responses concise and to-the-point")
        else:
            parts.append("- Provide detailed, thorough responses")

        # Formality
        formality = self.profile["formality"]
        if formality == "informal":
            parts.append("- Use casual, conversational language (the user is informal)")
        elif formality == "formal":
            parts.append("- Use professional, polished language")

        # Formatting
        if self.profile["prefers_bullets"]:
            parts.append("- Use bullet points when listing information")

        # Emoji
        if self.profile["uses_emoji"]:
            parts.append("- Feel free to use relevant emoji")
        else:
            parts.append("- Avoid emoji in responses")

        # Vocabulary
        vocab = self.profile["vocabulary_level"]
        if vocab == "simple":
            parts.append("- Use simple, straightforward language")
        elif vocab == "advanced":
            parts.append("- Use precise, technical vocabulary when appropriate")

        # Category-specific hints
        if category == "email":
            parts.append("- Match the user's email writing style")
            if formality == "informal":
                parts.append("- Keep emails friendly and direct, skip excessive pleasantries")
        elif category == "code":
            parts.append("- The user prefers clean, well-commented code")

        return "\n".join(parts)

    def get_profile_summary(self) -> str:
        """Get a human-readable summary of the learned style profile."""
        p = self.profile
        lines = [
            f"📊 Style Profile ({p['total_samples']} samples analyzed)",
            f"   Tone: {p['tone']} | Formality: {p['formality']}",
            f"   Avg sentence: {p['avg_sentence_length']} words",
            f"   Vocabulary: {p['vocabulary_level']}",
            f"   Uses emoji: {'✅' if p['uses_emoji'] else '❌'}",
            f"   Prefers bullets: {'✅' if p['prefers_bullets'] else '❌'}",
            f"   Prefers short: {'✅' if p['prefers_short'] else '❌'}",
        ]
        if p["common_phrases"]:
            lines.append(f"   Common phrases: {', '.join(p['common_phrases'][:5])}")
        if p["categories"]:
            cats = ", ".join(f"{k}:{v}" for k, v in p["categories"].items())
            lines.append(f"   Categories: {cats}")
        return "\n".join(lines)
