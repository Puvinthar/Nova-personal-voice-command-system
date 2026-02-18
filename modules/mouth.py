"""
mouth.py – Text-to-Speech module using pyttsx3 (Windows SAPI5).
Zero internet, near-zero CPU.
"""

from __future__ import annotations

import logging
import pyttsx3

import config

logger = logging.getLogger(__name__)


class Mouth:
    """Thin wrapper around pyttsx3 for SAPI5 speech synthesis."""

    def __init__(self) -> None:
        # We create a fresh engine per speak() call to avoid the
        # pyttsx3 "runAndWait hangs on second call" bug.
        self._test_engine()
        logger.info("Mouth (SAPI5 TTS) initialised.")

    # ── Private helpers ──────────────────────────────────────
    def _make_engine(self) -> pyttsx3.Engine:
        """Create and configure a fresh SAPI5 engine."""
        engine = pyttsx3.init(driverName="sapi5")
        engine.setProperty("rate", config.TTS_RATE)
        engine.setProperty("volume", config.TTS_VOLUME)

        if config.TTS_VOICE_KEYWORD:
            for voice in engine.getProperty("voices"):
                if config.TTS_VOICE_KEYWORD.lower() in voice.name.lower():
                    engine.setProperty("voice", voice.id)
                    logger.info("Voice set to: %s", voice.name)
                    break
        return engine

    def _test_engine(self) -> None:
        """Verify SAPI5 works at init time."""
        engine = self._make_engine()
        del engine

    # ── Public API ───────────────────────────────────────────
    def speak(self, text: str) -> None:
        """Speak *text* through the default audio output."""
        if not text:
            return
        logger.debug("Speaking: %s", text)
        print(f"[Jarvis] {text}")
        try:
            engine = self._make_engine()
            engine.say(text)
            engine.runAndWait()
            engine.stop()
            del engine
        except Exception:
            logger.exception("TTS failed for: %s", text)

    def list_voices(self) -> list[str]:
        """Return a list of available SAPI5 voice names."""
        engine = self._make_engine()
        voices = [v.name for v in engine.getProperty("voices")]
        del engine
        return voices
