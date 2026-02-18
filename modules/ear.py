"""
ear.py – Speech-to-Text module using Vosk (offline, CPU-only).
Provides asynchronous wake-word detection + command capture.
"""

from __future__ import annotations

import asyncio
import json
import logging
import queue
import sys
import time as _time

import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

import config

logger = logging.getLogger(__name__)


class Ear:
    """
    Async STT listener.

    Flow
    ----
    1. ``listen_for_wake_word()`` – blocks (async) until the wake word is heard.
    2. ``listen_for_command()``   – records a single utterance and returns text.
    """

    def __init__(self) -> None:
        SetLogLevel(-1)  # suppress Vosk's own logging
        try:
            self.model = Model(config.VOSK_MODEL_PATH)
        except Exception:
            logger.critical(
                "Vosk model not found at '%s'. "
                "Download from https://alphacephei.com/vosk/models and extract it there.",
                config.VOSK_MODEL_PATH,
            )
            sys.exit(1)

        self._audio_queue: queue.Queue[bytes] = queue.Queue()
        logger.info("Ear (Vosk STT) initialised  |  model: %s", config.VOSK_MODEL_PATH)

    # ── Sounddevice callback ─────────────────────────────────
    def _audio_callback(self, indata: bytes, frames: int, time_info, status) -> None:  # noqa: ANN001
        if status:
            logger.warning("Audio status: %s", status)
        self._audio_queue.put(bytes(indata))

    # ── Wake-word scanner (checks partials too) ──────────────
    def _scan_for_wake_word(self) -> bool:
        """
        Continuously feed audio to Vosk and check **both** partial and
        final results for the wake word.  Returns True as soon as the
        wake word is spotted.
        """
        # ── Grammar-constrained recogniser ──
        # By passing a JSON list of allowed words, Vosk restricts its
        # vocabulary and becomes much more accurate for wake-word detection.
        wake_grammar = json.dumps(
            [config.WAKE_WORD.lower(), "hey " + config.WAKE_WORD.lower(),
             "hi " + config.WAKE_WORD.lower(), "hello " + config.WAKE_WORD.lower()],
            ensure_ascii=False,
        )
        rec = KaldiRecognizer(self.model, config.SAMPLE_RATE, wake_grammar)

        # Drain any stale audio from a previous session
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        with sd.RawInputStream(
            samplerate=config.SAMPLE_RATE,
            blocksize=4000,
            dtype="int16",
            channels=1,
            callback=self._audio_callback,
        ):
            while True:
                try:
                    data = self._audio_queue.get(timeout=0.5)
                except queue.Empty:
                    continue

                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get("text", "").strip()
                    if text:
                        logger.debug("Heard (final): %s", text)
                        print(f"  [ear · final] {text}")
                    if config.WAKE_WORD.lower() in text.lower():
                        return True
                else:
                    partial = json.loads(rec.PartialResult())
                    text = partial.get("partial", "").strip()
                    if text:
                        logger.debug("Heard (partial): %s", text)
                        print(f"  [ear · partial] {text}")
                    if config.WAKE_WORD.lower() in text.lower():
                        return True

    # ── Command capture (waits for final result or timeout) ──
    def _capture_command(self, timeout: float = 8.0) -> str:
        """
        Record a single utterance and return the recognised text.
        Uses grammar-constrained recognition so Vosk only matches
        known commands.  *timeout* (seconds) caps how long we wait.
        """
        cmd_grammar = json.dumps(config.COMMAND_VOCABULARY, ensure_ascii=False)
        rec = KaldiRecognizer(self.model, config.SAMPLE_RATE, cmd_grammar)

        # Drain stale audio
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        deadline = _time.monotonic() + timeout
        with sd.RawInputStream(
            samplerate=config.SAMPLE_RATE,
            blocksize=4000,
            dtype="int16",
            channels=1,
            callback=self._audio_callback,
        ):
            while _time.monotonic() < deadline:
                try:
                    data = self._audio_queue.get(timeout=0.5)
                except queue.Empty:
                    continue

                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get("text", "").strip()
                    if text:
                        logger.debug("Command (final): %s", text)
                        print(f"  [ear · command] {text}")
                        return text

            # Timeout reached – grab whatever Vosk has so far
            final = json.loads(rec.FinalResult())
            text = final.get("text", "").strip()
            if text:
                logger.debug("Command (timeout-final): %s", text)
                print(f"  [ear · command/timeout] {text}")
            return text

    # ── Public async API ─────────────────────────────────────
    async def listen_for_wake_word(self) -> None:
        """Coroutine that yields control until the wake word is detected."""
        logger.info("Listening for wake word '%s' …", config.WAKE_WORD)
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._scan_for_wake_word)
        logger.info("Wake word detected!")

    async def listen_for_command(self, timeout: float = 8.0) -> str:
        """Coroutine that captures one spoken command after the wake word."""
        logger.info("Listening for command (timeout=%ss) …", timeout)
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(None, self._capture_command, timeout)
        logger.info("Command received: '%s'", text)
        return text
