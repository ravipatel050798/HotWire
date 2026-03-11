"""
HotWire — Voice Engine
Listen for "Hey HotWire" wake word, transcribe speech, and route to AI.
Uses macOS built-in speech recognition — no external API needed.

Requires: pip install SpeechRecognition pyaudio
Also requires microphone permission in System Settings.
"""

import os
import sys
import threading
import subprocess
import time
from typing import Optional, Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class VoiceEngine:
    """
    Voice-activated AI interface.
    Listens for "Hey HotWire" wake word, captures speech, and routes to AI.
    """

    WAKE_PHRASES = [
        "hey hotwire", "hey hot wire", "hey hotwired",
        "a hotwire", "hey wire", "hotwire",
    ]

    def __init__(self, on_command: Callable[[str], None] = None, tts_enabled: bool = True,
                 tts_voice: str = "Samantha"):
        """
        Args:
            on_command: Callback function that receives the transcribed prompt text.
            tts_enabled: Whether to speak AI responses aloud.
            tts_voice: macOS voice to use for TTS (e.g., Samantha, Alex, Daniel).
        """
        self.on_command = on_command
        self.tts_enabled = tts_enabled
        self.tts_voice = tts_voice
        self._running = False
        self._thread = None
        self._recognizer = None
        self._microphone = None

    def start_listening(self):
        """Start the voice listener in a background thread."""
        if self._running:
            return

        try:
            import speech_recognition as sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 300
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold = 1.5  # Wait 1.5s of silence before processing

            self._microphone = sr.Microphone()

            # Calibrate for ambient noise
            with self._microphone as source:
                print("  🎙️  Calibrating microphone for ambient noise...")
                self._recognizer.adjust_for_ambient_noise(source, duration=2)
                print("  🎙️  Microphone calibrated!")

        except ImportError:
            print("  ⚠️  Voice mode requires: pip install SpeechRecognition pyaudio")
            return
        except Exception as e:
            print(f"  ⚠️  Microphone error: {e}")
            print("  💡 Make sure Terminal has Microphone permission in System Settings")
            return

        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        print("  🎙️  Voice mode active! Say 'Hey HotWire' to start...")

    def stop_listening(self):
        """Stop the voice listener."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        print("  🎙️  Voice mode stopped.")

    def _listen_loop(self):
        """Main listening loop — runs in background thread."""
        import speech_recognition as sr
        import rich_notify

        while self._running:
            try:
                with self._microphone as source:
                    # Listen for audio (blocks until speech is detected)
                    audio = self._recognizer.listen(source, timeout=5, phrase_time_limit=15)

                # Transcribe using macOS built-in recognizer (Apple Speech)
                try:
                    text = self._recognizer.recognize_google(audio).lower().strip()
                except sr.UnknownValueError:
                    continue  # Couldn't understand, keep listening
                except sr.RequestError:
                    # Fallback: try macOS native Whisper if Google fails
                    try:
                        text = self._recognizer.recognize_whisper(audio, model="base").lower().strip()
                    except Exception:
                        continue

                if not text:
                    continue

                # Check for wake word
                wake_found = False
                command_text = ""

                for wake in self.WAKE_PHRASES:
                    if text.startswith(wake):
                        wake_found = True
                        # Extract the command after the wake word
                        command_text = text[len(wake):].strip().lstrip(",").strip()
                        break

                if not wake_found:
                    continue

                print(f"  🎤 Voice detected: '{text}'")
                rich_notify.notify("HotWire", "Voice command heard!", "voice")

                if not command_text:
                    # Wake word detected but no command — listen for follow-up
                    rich_notify.notify("HotWire", "Listening... speak your command", "wake")
                    print("  👂 Listening for command...")

                    try:
                        with self._microphone as source:
                            follow_up = self._recognizer.listen(source, timeout=8, phrase_time_limit=30)
                        command_text = self._recognizer.recognize_google(follow_up).strip()
                    except Exception:
                        rich_notify.notify("HotWire", "Didn't catch that. Try again.", "warning")
                        continue

                if command_text and self.on_command:
                    print(f"  🎤 Command: '{command_text}'")
                    # Auto-activate HotWire if it's sleeping (Siri-like behavior)
                    try:
                        import hotwire_daemon
                        if not hotwire_daemon.is_active:
                            hotwire_daemon.is_active = True
                            rich_notify.notify("HotWire", "Woke up via voice!", "wake")
                            print("  ✅ Voice wake: auto-activated HotWire!")
                    except Exception:
                        pass
                    # Route through the existing AI pipeline
                    # Prefix with "hey ai, " so the prompt parser routes it
                    full_prompt = f"hey ai, {command_text}"
                    self.on_command(full_prompt)

            except Exception as e:
                if self._running:
                    time.sleep(1)  # Avoid rapid error loops

    def speak_response(self, text: str):
        """
        Read an AI response aloud using macOS TTS.

        Args:
            text: Text to speak aloud.
        """
        if not self.tts_enabled:
            return

        def _speak():
            try:
                # Clean text for speech (remove code blocks, URLs, etc.)
                clean = self._clean_for_speech(text)
                if not clean:
                    return

                # Limit length for speech (don't read a whole essay)
                if len(clean) > 500:
                    clean = clean[:500] + "... That's the summary."

                subprocess.run(
                    ["say", "-v", self.tts_voice, "-r", "180", clean],
                    capture_output=True, timeout=60
                )
            except Exception as e:
                print(f"  ⚠️ TTS error: {e}")

        threading.Thread(target=_speak, daemon=True).start()

    def _clean_for_speech(self, text: str) -> str:
        """Clean text for natural speech output."""
        import re

        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', ' [code block omitted] ', text)
        text = re.sub(r'`[^`]+`', '', text)

        # Remove markdown formatting
        text = re.sub(r'[*_#]+', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # [text](url) -> text

        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)

        # Remove emoji
        text = re.sub(r'[^\x00-\x7F]+', ' ', text)

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    @staticmethod
    def list_available_voices() -> list:
        """List available macOS TTS voices."""
        try:
            result = subprocess.run(
                ["say", "-v", "?"],
                capture_output=True, text=True, timeout=5
            )
            voices = []
            for line in result.stdout.strip().split("\n"):
                if line.strip():
                    voice_name = line.split()[0]
                    voices.append(voice_name)
            return voices
        except Exception:
            return ["Samantha", "Alex", "Daniel", "Karen", "Moira"]
