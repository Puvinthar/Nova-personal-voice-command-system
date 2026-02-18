# Jarvis – Voice-Controlled OS Manipulator for Windows

> A fully **offline**, **CPU-only**, voice-controlled Windows assistant built with Python.
> No cloud APIs, no GPU required. Just speak and Jarvis obeys.

---

## Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Technology Stack & Packages](#technology-stack--packages)
4. [Module-by-Module Breakdown](#module-by-module-breakdown)
   - [config.py — Central Configuration](#configpy--central-configuration)
   - [modules/ear.py — Speech-to-Text (STT)](#modulesearpy--speech-to-text-stt)
   - [modules/mouth.py — Text-to-Speech (TTS)](#modulesmouthpy--text-to-speech-tts)
   - [modules/brain.py — Command Router](#modulesbrainpy--command-router)
   - [modules/health.py — System Health Monitor](#moduleshealthpy--system-health-monitor)
   - [jarvis.py — Main Entry Point](#jarvispy--main-entry-point)
5. [Async Architecture — How It All Connects](#async-architecture--how-it-all-connects)
6. [Supported Voice Commands](#supported-voice-commands)
7. [Quick Start Guide](#quick-start-guide)
8. [Building a Standalone .exe](#building-a-standalone-exe)
9. [Customisation Guide](#customisation-guide)
10. [Troubleshooting](#troubleshooting)
11. [System Requirements](#system-requirements)

---

## Overview

Jarvis is a modular voice assistant that:

- **Listens** for the wake word "Jarvis" using Vosk (offline speech recognition)
- **Understands** your command using grammar-constrained recognition (no NLP model needed)
- **Executes** Windows actions: open/close apps, check system health, lock PC, empty recycle bin, take screenshots, and more
- **Speaks back** results using Windows' built-in SAPI5 text-to-speech engine
- **Runs in a loop** — after each command, it returns to idle and waits for the wake word again

Everything runs on the CPU. No internet connection is needed at runtime.

---

## Project Structure

```
os manipulator/
├── jarvis.py              # Main async entry point (event loop)
├── config.py              # All tuneable settings in one place
├── requirements.txt       # pip/uv dependencies
├── model/                 # Vosk speech recognition model (~40 MB)
│   ├── conf/
│   ├── graph/
│   ├── am/
│   └── ...
├── modules/
│   ├── __init__.py        # Package marker
│   ├── ear.py             # STT – Vosk (offline, grammar-constrained)
│   ├── mouth.py           # TTS – pyttsx3 (Windows SAPI5)
│   ├── brain.py           # Command router / dispatcher
│   └── health.py          # System health via psutil
├── dist/
│   └── Jarvis.exe         # Compiled standalone executable
├── build/                 # PyInstaller build artefacts
├── Jarvis.spec            # PyInstaller spec file
└── README.md              # This file
```

---

## Technology Stack & Packages

### Third-Party Libraries (installed via pip/uv)

| Package | Version | Purpose | Why This Choice |
|---------|---------|---------|-----------------|
| **vosk** | ≥ 0.3.45 | Offline speech-to-text | Runs entirely on CPU, no cloud API, supports grammar-constrained recognition. Uses Kaldi under the hood. |
| **sounddevice** | ≥ 0.4.6 | Microphone audio capture | Provides a real-time `RawInputStream` with a callback, feeding PCM audio to Vosk. Wraps PortAudio. |
| **pyttsx3** | ≥ 2.90 | Text-to-speech | Hooks into Windows' native SAPI5 engine. Zero internet, near-zero CPU. Supports Microsoft David/Zira voices. |
| **psutil** | ≥ 5.9.0 | System health monitoring | Cross-platform API for CPU, RAM, Disk, and Battery stats. Used by the health module. |
| **pyinstaller** | ≥ 6.19 | Packaging into `.exe` | Compiles the entire project + Vosk model into a single standalone Windows executable. |

### Python Standard Library Modules Used

| Module | Where Used | Purpose |
|--------|-----------|---------|
| `asyncio` | `jarvis.py`, `ear.py` | Asynchronous event loop — keeps Jarvis idle-efficient while listening |
| `subprocess` | `brain.py` | Executes Windows shell commands: `start` (open apps), `taskkill` (close apps), `shutdown`, PowerShell scripts |
| `os` | `config.py`, `brain.py` | File path manipulation, environment access |
| `sys` | `config.py`, `ear.py` | PyInstaller `_MEIPASS` detection, process exit |
| `ctypes` | `brain.py` | Direct Windows API calls: `LockWorkStation()`, `SHEmptyRecycleBinW()` |
| `json` | `ear.py` | Parsing Vosk recognition results (returned as JSON strings) |
| `queue` | `ear.py` | Thread-safe queue bridging the sounddevice audio callback to the Vosk recogniser |
| `time` | `ear.py` | `monotonic()` for command capture timeout |
| `logging` | All modules | Structured debug/info/warning output |
| `platform` | `health.py` | OS version and machine info via `platform.uname()` |
| `socket` | `brain.py` | Local IP address lookup |
| `datetime` | `brain.py` | Current time/date formatting |

### Windows-Specific APIs

| API | Method | Purpose |
|-----|--------|---------|
| **SAPI5** | `pyttsx3.init("sapi5")` | Windows Speech API — provides built-in voices (David, Zira, Mark) |
| **user32.dll** | `ctypes.windll.user32.LockWorkStation()` | Locks the PC (Win+L equivalent) |
| **shell32.dll** | `ctypes.windll.shell32.SHEmptyRecycleBinW()` | Empties the Recycle Bin silently (no confirmation dialog) |
| **powrprof.dll** | `rundll32.exe powrprof.dll,SetSuspendState` | Puts the PC to sleep/standby |
| **PowerShell** | `subprocess.run(["powershell", ...])` | Screenshots (via .NET `System.Windows.Forms`), volume mute toggle |
| **cmd start** | `subprocess.Popen('start "" "app"', shell=True)` | Launches applications by name |
| **taskkill** | `subprocess.run(["taskkill", "/IM", ...])` | Force-kills running processes |

---

## Module-by-Module Breakdown

### `config.py` — Central Configuration

The single source of truth for all settings. No other file contains hardcoded values.

**Key settings:**

| Setting | Default | Description |
|---------|---------|-------------|
| `WAKE_WORD` | `"jarvis"` | The word that activates the assistant |
| `VOSK_MODEL_PATH` | `./model` | Path to the Vosk model directory |
| `SAMPLE_RATE` | `16000` | Microphone sample rate in Hz (Vosk expects 16 kHz) |
| `TTS_RATE` | `175` | Speech speed in words per minute |
| `TTS_VOLUME` | `1.0` | Volume from 0.0 to 1.0 |
| `TTS_VOICE_KEYWORD` | `None` | Set to `"Zira"` or `"David"` to pick a specific SAPI5 voice |
| `APP_ALIASES` | dict | Maps spoken app names → executable names (50+ entries) |
| `COMMAND_VOCABULARY` | list | ~130 phrases Vosk is allowed to recognise during command capture |

**`APP_ALIASES` explained:**
When you say "open firefox", the Brain looks up `"firefox"` in this dictionary and gets `"firefox"` (the executable name). For "open files", it maps to `"explorer"`. You can add any app by adding a line like `"my app": "myapp.exe"`.

**`COMMAND_VOCABULARY` explained:**
This is the grammar constraint. Vosk will **only** try to match phrases from this list. This prevents misrecognition (e.g., hearing "her disk" instead of "health check"). Every new spoken command must be added here.

**PyInstaller compatibility:**
```python
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
```
When running as a `.exe`, PyInstaller extracts bundled files to a temp directory and sets `sys._MEIPASS`. This line ensures the Vosk model is found in both development and production.

---

### `modules/ear.py` — Speech-to-Text (STT)

The "Ear" captures audio from the microphone and converts it to text using Vosk.

**Key class: `Ear`**

| Method | Description |
|--------|-------------|
| `__init__()` | Loads the Vosk model from disk, creates an audio queue |
| `_audio_callback()` | Called by `sounddevice` on every audio chunk — pushes raw PCM bytes into a `queue.Queue` |
| `_scan_for_wake_word()` | Grammar-constrained recognition: only matches "jarvis" / "hey jarvis" / "hi jarvis" / "hello jarvis". Checks **both** partial and final results for instant detection. |
| `_capture_command()` | Grammar-constrained recognition using `COMMAND_VOCABULARY`. Has an 8-second timeout. Returns the best match. |
| `listen_for_wake_word()` | Async wrapper — runs `_scan_for_wake_word()` in a thread-pool executor so the asyncio loop stays free |
| `listen_for_command()` | Async wrapper — runs `_capture_command()` in a thread-pool executor |

**How grammar-constrained recognition works:**
```python
grammar = json.dumps(["jarvis", "hey jarvis", "hi jarvis", "hello jarvis"])
rec = KaldiRecognizer(model, 16000, grammar)
```
By passing a JSON list of allowed phrases to `KaldiRecognizer`, Vosk restricts its search space. Instead of trying to match against the entire English vocabulary (which leads to mistakes like "she is gone" for "hi jarvis"), it only picks from the provided list. This dramatically improves accuracy for known commands.

**Audio pipeline:**
```
Microphone → sounddevice.RawInputStream (16kHz, mono, int16)
           → callback pushes bytes into queue.Queue
           → Vosk KaldiRecognizer.AcceptWaveform(data)
           → JSON result: {"text": "open chrome"} or {"partial": "open chr"}
```

**Why partial results matter for wake word:**
A single word like "Jarvis" often stays as a partial result (Vosk waits for more speech before finalising). By checking `PartialResult()` too, we detect the wake word instantly without waiting for silence.

---

### `modules/mouth.py` — Text-to-Speech (TTS)

The "Mouth" speaks text aloud using Windows' built-in SAPI5 voice engine.

**Key class: `Mouth`**

| Method | Description |
|--------|-------------|
| `__init__()` | Verifies SAPI5 works at init time |
| `_make_engine()` | Creates a fresh `pyttsx3` engine configured with rate, volume, and voice |
| `speak(text)` | Creates engine → says text → `runAndWait()` → destroys engine |
| `list_voices()` | Returns available SAPI5 voice names |

**The "fresh engine per call" pattern:**
```python
def speak(self, text):
    engine = self._make_engine()   # Create new
    engine.say(text)
    engine.runAndWait()
    engine.stop()
    del engine                     # Destroy
```
This solves a well-known `pyttsx3` bug where `runAndWait()` hangs on the second call when reusing the same engine instance. By creating and destroying the engine for every utterance, we guarantee reliable speech output every time.

**SAPI5 voices** (pre-installed on Windows):
- **Microsoft David** — Male, US English
- **Microsoft Zira** — Female, US English
- **Microsoft Mark** — Male (if installed)

Set `TTS_VOICE_KEYWORD = "Zira"` in `config.py` to switch.

---

### `modules/brain.py` — Command Router

The "Brain" parses recognised text and dispatches to the correct handler.

**Key class: `Brain`**

| Method | What It Does | Windows API Used |
|--------|-------------|-----------------|
| `process(command)` | Main dispatcher — keyword-matches the command and calls the right handler | — |
| `handle_health()` | Returns full CPU/RAM/Disk/Battery report | `psutil` |
| `handle_open(app)` | Opens an application by name | `start` shell command |
| `handle_close(app)` | Force-kills a running application | `taskkill /IM /F` |
| `handle_lock()` | Locks the workstation | `ctypes.windll.user32.LockWorkStation()` |
| `handle_empty_recycle_bin()` | Empties the Recycle Bin silently | `ctypes.windll.shell32.SHEmptyRecycleBinW()` |
| `handle_shutdown()` | Shuts down in 10 seconds | `shutdown /s /t 10` |
| `handle_restart()` | Restarts in 10 seconds | `shutdown /r /t 10` |
| `handle_screenshot()` | Captures the screen to Desktop | PowerShell + .NET `System.Drawing` |
| `handle_mute()` | Toggles system mute | PowerShell + `WScript.Shell.SendKeys` |
| `handle_time()` | Speaks current time and date | `datetime.now()` |
| `handle_ip()` | Speaks local IP address | `socket.gethostbyname()` |
| `handle_sleep()` | Puts PC to sleep | `rundll32.exe powrprof.dll,SetSuspendState` |

**How command matching works:**
The `process()` method uses a simple priority-ordered `if/elif` chain with keyword matching:
```python
if any(kw in cmd for kw in ("health", "status", "diagnostics")):
    response = self.handle_health()
elif cmd.startswith("open "):
    app_name = cmd.removeprefix("open ").strip()
    response = self.handle_open(app_name)
```
This is intentionally simple — no ML model needed. Since the Ear module already grammar-constrains what Vosk can recognise, the Brain only receives clean, expected phrases.

**Conversational responses:**
Every handler returns a Jarvis-style response that gets spoken aloud:
- "Opening firefox for you, sir."
- "Running a full system health check, sir."
- "Goodbye, Commander. It was a pleasure serving you. Jarvis signing off."

---

### `modules/health.py` — System Health Monitor

Pure functions that use `psutil` to query Windows hardware stats.

| Function | Returns |
|----------|---------|
| `cpu_report()` | CPU usage %, frequency in MHz, physical/logical core count |
| `ram_report()` | RAM usage %, used GB / total GB |
| `disk_report()` | Per-drive usage for all fixed drives: % used, free GB, total GB |
| `battery_report()` | Battery %, plugged in / on battery, time remaining |
| `full_health_report()` | All of the above combined into one string |
| `system_info()` | OS name, version, machine type, hostname |

**How `psutil` works under the hood on Windows:**
- **CPU**: Reads performance counters via `NtQuerySystemInformation`
- **RAM**: Calls `GlobalMemoryStatusEx` (Win32 API)
- **Disk**: Uses `GetDiskFreeSpaceExW` for each partition
- **Battery**: Reads `GetSystemPowerStatus` (IOCTL to the battery driver)

---

### `jarvis.py` — Main Entry Point

The orchestrator that ties all modules together in an async event loop.

**Flow:**
```python
async def main():
    mouth = Mouth()                              # Init TTS
    ear = Ear()                                  # Init STT + Vosk model
    brain = Brain(mouth)                         # Init command router

    mouth.speak("Jarvis online...")              # Startup greeting

    while True:
        await ear.listen_for_wake_word()         # Phase 1: Idle
        mouth.speak("At your service, sir...")   # Acknowledge
        command = await ear.listen_for_command() # Phase 2: Listen
        brain.process(command)                   # Phase 3: Execute + Speak
        # Loop back to Phase 1
```

**Why `asyncio`?**
Audio recording is a blocking I/O operation. By using `asyncio.get_event_loop().run_in_executor()`, we run the blocking Vosk recognition in a thread pool while keeping the main event loop responsive. This is the foundation for future features like timers or notifications running in parallel.

---

## Async Architecture — How It All Connects

```
┌─────────────────────────────────────────────────────────────┐
│                    asyncio Event Loop                       │
│                                                             │
│   ┌─────────┐  wake word   ┌─────────┐  command text       │
│   │   Ear   │─────────────►│   Ear   │────────────┐        │
│   │ (idle)  │  grammar:    │(active) │  grammar:  │        │
│   │         │  "jarvis"    │         │  130 cmds  │        │
│   └─────────┘              └─────────┘            ▼        │
│       ▲                                     ┌──────────┐   │
│       │           response text             │  Brain   │   │
│       │◄────────────────────────────────────│ (router) │   │
│       │                                     └────┬─────┘   │
│       │                                          │         │
│       │              ┌─────────┐                 │         │
│       └──────────────│  Mouth  │◄────────────────┘         │
│                      │  (TTS)  │                           │
│                      └─────────┘                           │
│                                                             │
│   ┌──────────────────────────────────────────────────────┐  │
│   │  Thread Pool Executor (blocking I/O runs here)       │  │
│   │  • sounddevice.RawInputStream (mic capture)          │  │
│   │  • KaldiRecognizer.AcceptWaveform (Vosk decoding)    │  │
│   │  • pyttsx3 engine.runAndWait (SAPI5 speech)          │  │
│   └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

         │                                         │
         ▼                                         ▼
┌─────────────────┐                    ┌────────────────────┐
│   Microphone    │                    │   Windows APIs     │
│  (sounddevice)  │                    │  subprocess/ctypes │
│  16kHz mono PCM │                    │  PowerShell/cmd    │
└─────────────────┘                    └────────────────────┘
```

**Data flow for a single interaction:**

1. **Mic → Ear**: `sounddevice.RawInputStream` captures 16kHz mono PCM audio in 4000-byte blocks via a callback, pushing them into a `queue.Queue`
2. **Ear → Vosk**: Main thread pulls from the queue and feeds `KaldiRecognizer.AcceptWaveform(data)`. Vosk returns JSON with `"text"` (final) or `"partial"` results
3. **Ear → Brain**: The recognised text string (e.g., `"open chrome"`) is passed to `Brain.process()`
4. **Brain → OS**: The Brain dispatches to a handler which calls `subprocess`, `ctypes`, or `psutil`
5. **Brain → Mouth**: The handler returns a response string (e.g., `"Opening chrome for you, sir."`)
6. **Mouth → Speaker**: `pyttsx3` creates a SAPI5 engine, speaks the text, and destroys the engine

---

## Supported Voice Commands

### System Health
| Command | Action |
|---------|--------|
| "check system health" / "system status" / "diagnostics" | Full CPU + RAM + Disk + Battery report |
| "cpu" / "cpu usage" / "check cpu" | CPU usage, frequency, core count |
| "ram" / "memory" / "how much ram" | RAM usage and available |
| "battery" / "battery status" / "how much battery" | Battery %, plugged/unplugged, time remaining |
| "disk" / "storage" / "disk space" | Free space on all fixed drives |
| "system info" / "computer info" | OS version, machine name |

### Open Applications
| Command | Action |
|---------|--------|
| "open chrome" / "open google chrome" | Opens Google Chrome |
| "open firefox" / "open mozilla firefox" | Opens Mozilla Firefox |
| "open edge" / "open microsoft edge" | Opens Microsoft Edge |
| "open notepad" / "open calculator" | Opens Notepad / Calculator |
| "open files" / "open file explorer" / "open my documents" | Opens File Explorer |
| "open word" / "open excel" / "open powerpoint" | Opens MS Office apps |
| "open spotify" / "open discord" / "open telegram" | Opens media/social apps |
| "open vscode" / "open vs code" | Opens Visual Studio Code |
| "open task manager" / "open paint" / "open settings" | Opens system utilities |
| "open terminal" / "open powershell" / "open cmd" | Opens terminal apps |

### Close Applications
| Command | Action |
|---------|--------|
| "close chrome" / "close firefox" / "close edge" | Force-closes the browser |
| "kill notepad" / "kill discord" / "kill spotify" | Force-kills the process |

### System Actions
| Command | Action |
|---------|--------|
| "lock the pc" / "lock computer" / "lock screen" | Locks the workstation |
| "empty the recycle bin" / "clear trash" | Empties Recycle Bin silently |
| "screenshot" / "take screenshot" / "capture screen" | Saves screenshot to Desktop |
| "mute" / "toggle mute" / "unmute" | Toggles system volume mute |
| "what time is it" / "date" / "what day is it" | Speaks current time and date |
| "ip address" / "what is my ip" | Speaks local IP address |
| "sleep" / "standby" / "go to sleep" | Puts PC to sleep |
| "shutdown" / "turn off" / "power off" | Shuts down in 10 seconds |
| "restart" / "reboot" | Restarts in 10 seconds |

### Exit Jarvis
| Command | Action |
|---------|--------|
| "goodbye" / "goodbye jarvis" / "bye bye" | Jarvis says farewell and shuts down |
| "exit" / "quit" / "stop" / "good night" | Same — exits the assistant |

---

## Quick Start Guide

### Prerequisites

- **Python 3.10+** installed (recommended: 3.12)
- **Windows 10 or 11**
- A working **microphone**
- **uv** package manager (optional but recommended — faster than pip)

### Step 1: Install Dependencies

```powershell
# Using uv (recommended)
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt

# Or using pip
pip install -r requirements.txt
```

### Step 2: Download the Vosk Model

1. Go to [https://alphacephei.com/vosk/models](https://alphacephei.com/vosk/models)
2. Download **vosk-model-small-en-us-0.15** (~40 MB, CPU-friendly)
3. Extract the archive
4. Rename the extracted folder to `model`
5. Place it in the project root:
   ```
   os manipulator/model/conf/...
   os manipulator/model/graph/...
   os manipulator/model/am/...
   ```

### Step 3: Run Jarvis

```powershell
.venv\Scripts\activate
python jarvis.py
```

You'll hear: *"Jarvis online. All systems nominal, Commander."*

Say **"Jarvis"** → hear *"At your service, sir"* → speak a command.

---

## Building a Standalone `.exe`

### Step 1: Install PyInstaller

```powershell
uv pip install pyinstaller
# or: pip install pyinstaller
```

### Step 2: Build

```powershell
.venv\Scripts\activate
pyinstaller --noconsole --onefile --add-data "model;model" --collect-all vosk --hidden-import vosk --name Jarvis jarvis.py
```

| Flag | Purpose |
|------|---------|
| `--noconsole` | Hides the console window — Jarvis runs as a silent background process |
| `--onefile` | Bundles everything into a single `Jarvis.exe` (~65 MB) |
| `--add-data "model;model"` | Includes the Vosk model directory inside the executable |
| `--collect-all vosk` | Bundles Vosk's native DLLs (libvosk, kaldi binaries) |
| `--hidden-import vosk` | Ensures Vosk's Python bindings are included |
| `--name Jarvis` | Names the output `Jarvis.exe` |

### Step 3: Run the EXE

```powershell
dist\Jarvis.exe
```

Or double-click it in File Explorer. It runs silently (no console window). Say **"Jarvis"** to interact. Say **"goodbye"** or end it from Task Manager to stop.

### How PyInstaller Finds the Model at Runtime

When built with `--onefile`, PyInstaller extracts bundled files to a temp directory (`C:\Users\...\AppData\Local\Temp\_MEI*`). The `config.py` handles this automatically:

```python
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
VOSK_MODEL_PATH = os.path.join(BASE_DIR, "model")
```

`sys._MEIPASS` is set by PyInstaller at runtime. When running as a normal script, it falls back to the script's own directory.

---

## Customisation Guide

### Add a New App

Edit `APP_ALIASES` in `config.py`:
```python
APP_ALIASES = {
    ...
    "my app": "myapp",          # Maps spoken name → executable
    "photoshop": "photoshop",
}
```

Then add the voice command to `COMMAND_VOCABULARY`:
```python
COMMAND_VOCABULARY = [
    ...
    "open my app", "open photoshop",
]
```

### Add a New Command

1. Add the phrase to `COMMAND_VOCABULARY` in `config.py`
2. Add an `elif` branch in `Brain.process()` in `brain.py`
3. Write a `handle_*()` method that returns a response string

Example — adding a "wifi status" command:
```python
# config.py — add to COMMAND_VOCABULARY
"wifi status", "check wifi",

# brain.py — add in process()
elif "wifi" in cmd:
    response = self.handle_wifi()

# brain.py — add handler
def handle_wifi(self) -> str:
    result = subprocess.run(
        ["netsh", "wlan", "show", "interfaces"],
        capture_output=True, text=True
    )
    if "connected" in result.stdout.lower():
        return "You are connected to WiFi, sir."
    return "WiFi appears to be disconnected, sir."
```

### Change the Wake Word

Edit `config.py`:
```python
WAKE_WORD = "computer"   # or any word Vosk can recognise
```

### Change the Voice

```python
TTS_VOICE_KEYWORD = "Zira"    # Female voice
# or
TTS_VOICE_KEYWORD = "David"   # Male voice (default)
```

### Adjust Speech Speed

```python
TTS_RATE = 150    # Slower
TTS_RATE = 200    # Faster (default: 175)
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **"Vosk model not found"** | Download the model and place it in `./model/`. See [Step 2](#step-2-download-the-vosk-model). |
| **Jarvis doesn't hear me** | Check Windows Settings → System → Sound → Input. Ensure your mic is selected and volume is up. |
| **Jarvis hears wrong words** | This is fixed by grammar-constrained recognition. Make sure your command is in `COMMAND_VOCABULARY` in `config.py`. |
| **TTS only speaks once then stops** | Fixed — `mouth.py` creates a fresh `pyttsx3` engine per call to avoid the `runAndWait()` hang bug. |
| **EXE crashes with "cannot find vosk"** | Rebuild with `--collect-all vosk --hidden-import vosk`. See [Building](#step-2-build). |
| **EXE can't overwrite (PermissionError)** | Close/kill the running `Jarvis.exe` from Task Manager before rebuilding. |
| **`python` not found after `uv venv`** | Activate the venv first: `.venv\Scripts\activate` |

---

## System Requirements

| Component | Requirement |
|-----------|-------------|
| **OS** | Windows 10 / 11 |
| **Python** | 3.10+ (3.12 recommended) |
| **CPU** | Any modern x86-64 processor |
| **GPU** | Not required |
| **RAM** | ~200 MB (Vosk model + Python runtime) |
| **Disk** | ~100 MB (project) + ~65 MB (exe if built) |
| **Microphone** | Any working input device |
| **Internet** | Not required at runtime |
| **Speakers** | Required for TTS output |

---

