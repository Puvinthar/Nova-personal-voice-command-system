"""
jarvis.py – Main entry point for the Jarvis OS Manipulator.

Async event loop:
  1. Idle   → Ear listens for wake word ("Jarvis").
  2. Active → Ear captures a command → Brain processes it → Mouth replies.
  3. Repeat.
"""

from __future__ import annotations

import asyncio
import logging
import sys

import config
from modules.mouth import Mouth
from modules.ear import Ear
from modules.brain import Brain

# ── Logging setup ────────────────────────────────────────────
logging.basicConfig(
    level=logging.WARNING,  # suppress noisy third-party logs
    format="%(asctime)s │ %(name)-18s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
# Only our modules get DEBUG
for name in ("Jarvis", "modules.ear", "modules.mouth", "modules.brain", "modules.health"):
    logging.getLogger(name).setLevel(logging.DEBUG)
logger = logging.getLogger("Jarvis")


async def main() -> None:
    """Core async loop: wake → listen → act → repeat."""
    mouth = Mouth()
    ear = Ear()
    brain = Brain(mouth)

    mouth.speak("Jarvis online. All systems nominal, Commander. How can I help you?")
    logger.info("Jarvis is ready.  Say '%s' to activate.", config.WAKE_WORD)

    while True:
        try:
            # Phase 1 – Idle: wait for wake word (non-blocking to the event loop)
            await ear.listen_for_wake_word()

            # Phase 2 – Active: acknowledge and capture command
            mouth.speak("At your service, sir. What can I do for you?")
            command = await ear.listen_for_command(timeout=8.0)

            if command:
                # Phase 3 – Execute
                brain.process(command)
            else:
                mouth.speak("I didn't hear a command, sir. Going back to standby.")

        except KeyboardInterrupt:
            mouth.speak("Keyboard interrupt detected. Shutting down, Commander.")
            break
        except SystemExit:
            break
        except Exception:
            logger.exception("Unexpected error in main loop")
            mouth.speak("An error occurred, sir. Don't worry, returning to standby.")

    logger.info("Jarvis shut down.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[Jarvis] Interrupted. Goodbye.")
        sys.exit(0)
