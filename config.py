"""
config.py – Central configuration for Jarvis.
Edit these values to customise behaviour without touching module code.
"""

import os
import sys

# Base directory – works both as a script and as a PyInstaller .exe
BASE_DIR: str = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))

# ─── Wake Word ───────────────────────────────────────────────
WAKE_WORD: str = "jarvis"

# ─── Vosk STT ────────────────────────────────────────────────
# Path to the extracted Vosk model directory.
# Download a small English model from https://alphacephei.com/vosk/models
# Recommended: vosk-model-small-en-us-0.15  (~40 MB, CPU-friendly)
VOSK_MODEL_PATH: str = os.path.join(BASE_DIR, "model")

# Microphone sample rate (16 kHz is Vosk's default)
SAMPLE_RATE: int = 16000

# ─── pyttsx3 TTS ─────────────────────────────────────────────
TTS_RATE: int = 175          # Words per minute
TTS_VOLUME: float = 1.0      # 0.0 – 1.0
# Voice id – None picks the first available SAPI5 voice.
# Set to a substring like "Zira" or "David" to auto-select.
TTS_VOICE_KEYWORD: str | None = None

# ─── Application aliases ─────────────────────────────────────
# Maps spoken names → executables / start-menu names.
APP_ALIASES: dict[str, str] = {
    # Browsers
    "chrome":           "chrome",
    "google chrome":    "chrome",
    "google":           "chrome",
    "browser":          "chrome",
    "firefox":          "firefox",
    "mozilla firefox":  "firefox",
    "mozilla":          "firefox",
    "edge":             "msedge",
    "microsoft edge":   "msedge",
    "brave":            "brave",
    "opera":            "opera",
    # Productivity
    "notepad":          "notepad",
    "calculator":       "calc",
    "calc":             "calc",
    "file explorer":    "explorer",
    "files":            "explorer",
    "explorer":         "explorer",
    "my files":         "explorer",
    "my documents":     "explorer",
    "word":             "winword",
    "microsoft word":   "winword",
    "excel":            "excel",
    "microsoft excel":  "excel",
    "powerpoint":       "powerpnt",
    "microsoft powerpoint": "powerpnt",
    # Media & Social
    "spotify":          "spotify",
    "discord":          "discord",
    "telegram":         "telegram",
    "whatsapp":         "whatsapp",
    "vlc":              "vlc",
    "media player":     "wmplayer",
    # Dev tools
    "vscode":           "code",
    "vs code":          "code",
    "visual studio code": "code",
    "visual studio":    "devenv",
    "git bash":         "git-bash",
    "github desktop":   "GitHubDesktop",
    # System utilities
    "task manager":     "taskmgr",
    "paint":            "mspaint",
    "snipping tool":    "SnippingTool",
    "settings":         "ms-settings:",
    "control panel":    "control",
    "command prompt":   "cmd",
    "cmd":              "cmd",
    "terminal":         "wt",
    "powershell":       "powershell",
    "clock":            "ms-clock:",
    "camera":           "microsoft.windows.camera:",
    "store":            "ms-windows-store:",
    "maps":             "bingmaps:",
    "weather":          "bingweather:",
}

# ─── Command vocabulary (grammar-constrained recognition) ────
# Vosk will ONLY try to match these phrases during command capture.
# Add new commands here when you add handlers in brain.py.
COMMAND_VOCABULARY: list[str] = [
    # Health / status
    "check system health", "system health", "health check", "system check",
    "system status", "status", "diagnostics", "check health",
    "check cpu", "cpu usage", "cpu", "how is the cpu",
    "check ram", "ram usage", "ram", "memory", "memory usage", "how much ram",
    "check battery", "battery", "battery status", "how much battery", "battery level",
    "check disk", "disk", "disk usage", "storage", "how much storage", "disk space",
    "system info", "computer info", "system information",

    # Open / launch browsers
    "open chrome", "open google chrome", "open google", "open browser",
    "open firefox", "open mozilla firefox", "open mozilla",
    "open edge", "open microsoft edge",
    "open brave", "open opera",
    "launch chrome", "launch firefox", "launch edge", "launch browser",
    "start chrome", "start firefox", "start edge",

    # Open / launch productivity
    "open notepad", "open calculator", "open calc",
    "open file explorer", "open explorer", "open files", "open my files", "open my documents",
    "open word", "open microsoft word",
    "open excel", "open microsoft excel",
    "open powerpoint", "open microsoft powerpoint",

    # Open / launch media & social
    "open spotify", "open discord", "open telegram", "open whatsapp",
    "open vlc", "open media player",

    # Open / launch dev tools
    "open vscode", "open vs code", "open visual studio code", "open visual studio",
    "open git bash", "open github desktop",

    # Open / launch system utilities
    "open task manager", "open paint", "open snipping tool",
    "open settings", "open control panel",
    "open command prompt", "open cmd", "open terminal", "open powershell",
    "open camera", "open clock", "open store", "open maps", "open weather",

    # Close / kill apps
    "close chrome", "close firefox", "close edge", "close brave",
    "close notepad", "close calculator",
    "close spotify", "close discord", "close telegram", "close whatsapp",
    "close explorer", "close word", "close excel", "close powerpoint",
    "close vlc", "close vscode", "close vs code",
    "close task manager", "close paint",
    "kill chrome", "kill firefox", "kill edge",
    "kill notepad", "kill discord", "kill spotify",

    # System actions
    "lock the pc", "lock the computer", "lock the screen",
    "lock pc", "lock computer", "lock screen", "lock it",
    "empty the recycle bin", "empty recycle bin", "clear recycle bin",
    "clear trash", "empty trash", "delete trash",
    "take a screenshot", "screenshot", "take screenshot", "capture screen",
    "mute", "mute volume", "toggle mute", "unmute",
    "what time is it", "what is the time", "time", "tell me the time",
    "date", "what is the date", "what day is it", "tell me the date",
    "what is today",
    "ip address", "what is my ip", "my ip address", "what is my ip address",
    "sleep", "standby", "go to sleep", "put to sleep",
    "shutdown", "shut down", "shut down the computer", "turn off",
    "turn off the computer", "power off",
    "restart", "reboot", "restart the computer", "restart the pc",

    # Exit Jarvis
    "goodbye", "goodbye jarvis", "bye", "bye jarvis", "bye bye",
    "exit", "quit", "stop", "stop jarvis",
    "good night", "good night jarvis",
    "thank you goodbye", "thanks bye",
    "that's all", "nothing else",
]

# ─── Logging ──────────────────────────────────────────────────
LOG_LEVEL: str = "DEBUG"
