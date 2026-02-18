"""
brain.py – Command router / NLP-lite "Brain" module.
Parses spoken text and dispatches to the correct action.
"""

from __future__ import annotations

import ctypes
import logging
import os
import subprocess
from typing import TYPE_CHECKING

import config
from modules import health

if TYPE_CHECKING:
    from modules.mouth import Mouth

logger = logging.getLogger(__name__)


class Brain:
    """
    Decides what to do with a recognised voice command and executes it.

    Every public ``handle_*`` method returns a *response string* that
    the Mouth module will speak back to the user.
    """

    def __init__(self, mouth: Mouth) -> None:
        self.mouth = mouth

    # ── Main dispatcher ──────────────────────────────────────
    def process(self, command: str) -> None:
        """Route *command* to the matching handler and speak the result."""
        cmd = command.lower().strip()
        if not cmd:
            self.mouth.speak("I didn't catch that. Could you repeat?")
            return

        response: str | None = None

        # ── System Health ────────────────────────────────────
        if any(kw in cmd for kw in ("health", "status", "system check", "diagnostics")):
            response = self.handle_health()

        elif "cpu" in cmd:
            response = health.cpu_report()

        elif "ram" in cmd or "memory" in cmd:
            response = health.ram_report()

        elif "battery" in cmd:
            response = health.battery_report()

        elif "disk" in cmd or "storage" in cmd:
            response = health.disk_report()

        elif "system info" in cmd or "computer info" in cmd:
            response = health.system_info()

        # ── Open application ─────────────────────────────────
        elif cmd.startswith("open "):
            app_name = cmd.removeprefix("open ").strip()
            response = self.handle_open(app_name)

        elif cmd.startswith("launch "):
            app_name = cmd.removeprefix("launch ").strip()
            response = self.handle_open(app_name)

        elif cmd.startswith("start "):
            app_name = cmd.removeprefix("start ").strip()
            response = self.handle_open(app_name)

        # ── Close / kill application ─────────────────────────
        elif cmd.startswith("close ") or cmd.startswith("kill "):
            app_name = cmd.split(maxsplit=1)[1]
            response = self.handle_close(app_name)

        # ── Lock PC ──────────────────────────────────────────
        elif "lock" in cmd:
            response = self.handle_lock()

        # ── Empty Recycle Bin ────────────────────────────────
        elif "recycle" in cmd or "trash" in cmd or "empty" in cmd:
            response = self.handle_empty_recycle_bin()

        # ── Shutdown / Restart ───────────────────────────────
        elif any(kw in cmd for kw in ("shutdown", "shut down", "turn off", "power off")):
            response = self.handle_shutdown()

        elif "restart" in cmd or "reboot" in cmd:
            response = self.handle_restart()

        # ── Screenshot ───────────────────────────────────────
        elif "screenshot" in cmd or "capture screen" in cmd:
            response = self.handle_screenshot()

        # ── Volume controls ──────────────────────────────────
        elif "mute" in cmd or "unmute" in cmd:
            response = self.handle_mute()

        # ── Time / Date ──────────────────────────────────────
        elif any(kw in cmd for kw in ("time", "date", "today", "day")):
            response = self.handle_time()

        # ── IP Address ───────────────────────────────────────
        elif "ip" in cmd:
            response = self.handle_ip()

        # ── Sleep / Standby ──────────────────────────────────
        elif "sleep" in cmd or "standby" in cmd:
            response = self.handle_sleep()

        # ── Goodbye ──────────────────────────────────────────
        elif any(kw in cmd for kw in (
            "goodbye", "bye", "exit", "quit", "stop",
            "good night", "that's all", "nothing else",
        )):
            self.mouth.speak("Goodbye, Commander. It was a pleasure serving you. Jarvis signing off.")
            raise SystemExit(0)

        # ── Fallback ───────────────────────────────────────
        else:
            response = f"I'm sorry sir, I didn't quite understand that. Could you say it again?"

        if response:
            self.mouth.speak(response)

    # ═══════════════════════════════════════════════════════════
    #  Handler methods
    # ═══════════════════════════════════════════════════════════

    def handle_health(self) -> str:
        self.mouth.speak("Running a full system health check, sir.")
        report = health.full_health_report()
        return f"Here are the results. {report}"

    def handle_open(self, app_name: str) -> str:
        executable = config.APP_ALIASES.get(app_name.lower(), app_name)
        try:
            # 'start' is a shell built-in, so shell=True is required
            subprocess.Popen(
                f'start "" "{executable}"',
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return f"Opening {app_name} for you, sir."
        except Exception as exc:
            logger.exception("Failed to open '%s'", app_name)
            return f"Sorry sir, I couldn't open {app_name}. {exc}"

    def handle_close(self, app_name: str) -> str:
        executable = config.APP_ALIASES.get(app_name.lower(), app_name)
        try:
            subprocess.run(
                ["taskkill", "/IM", f"{executable}.exe", "/F"],
                capture_output=True,
                text=True,
                check=True,
            )
            return f"Done. {app_name} has been closed."
        except subprocess.CalledProcessError:
            return f"I couldn't close {app_name}, sir. It may not be running."

    def handle_lock(self) -> str:
        logger.info("Locking workstation.")
        self.mouth.speak("Locking your PC now, sir. See you soon.")
        ctypes.windll.user32.LockWorkStation()
        return ""

    def handle_empty_recycle_bin(self) -> str:
        logger.info("Emptying Recycle Bin.")
        try:
            # SHEmptyRecycleBinW(hwnd, root, flags)
            # Flags: 0x07 = SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x07)
            return "Done, sir. The Recycle Bin has been emptied."
        except Exception as exc:
            logger.exception("Failed to empty Recycle Bin")
            return f"Sorry sir, I couldn't empty the Recycle Bin. {exc}"

    def handle_shutdown(self) -> str:
        self.mouth.speak("Initiating shutdown sequence. Your PC will shut down in 10 seconds, sir.")
        subprocess.Popen("shutdown /s /t 10", shell=True)
        return ""

    def handle_restart(self) -> str:
        self.mouth.speak("Restarting your system in 10 seconds, sir. Hold tight.")
        subprocess.Popen("shutdown /r /t 10", shell=True)
        return ""

    def handle_screenshot(self) -> str:
        """Take a screenshot using PowerShell and .NET."""
        save_path = os.path.join(os.path.expanduser("~"), "Desktop", "screenshot.png")
        ps_script = f"""
        Add-Type -AssemblyName System.Windows.Forms
        $screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
        $bitmap = New-Object System.Drawing.Bitmap($screen.Width, $screen.Height)
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        $graphics.CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size)
        $bitmap.Save('{save_path}')
        $graphics.Dispose()
        $bitmap.Dispose()
        """
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True,
                check=True,
            )
            return f"Screenshot captured and saved to your Desktop, sir."
        except subprocess.CalledProcessError as exc:
            logger.exception("Screenshot failed")
            return f"Sorry sir, I couldn't take the screenshot. {exc}"

    def handle_mute(self) -> str:
        """Toggle system mute via PowerShell + nircmd or SendKeys."""
        ps = (
            "$wsh = New-Object -ComObject WScript.Shell; "
            "$wsh.SendKeys([char]173)"  # VK_VOLUME_MUTE
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
        )
        return "Done, sir. I've toggled the system mute."

    def handle_time(self) -> str:
        from datetime import datetime
        now = datetime.now()
        return f"Sir, it's currently {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d, %Y')}."

    def handle_ip(self) -> str:
        import socket
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        return f"Sir, your local IP address is {ip}."

    def handle_sleep(self) -> str:
        logger.info("Putting PC to sleep.")
        self.mouth.speak("Putting your PC to sleep now, sir. Sweet dreams.")
        subprocess.Popen(
            "rundll32.exe powrprof.dll,SetSuspendState 0,1,0",
            shell=True,
        )
        return "Putting the computer to sleep."
