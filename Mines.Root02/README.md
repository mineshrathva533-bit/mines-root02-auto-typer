# mines.root02 — Desktop Auto Typer Application for Windows

A lightweight, 100% free, offline, native Windows 11-inspired desktop Auto Typer designed by **mines.root02** for personal productivity, macro automation, and **faithful exact text reproduction**.

The application preserves every character, uppercase/lowercase letter, word order, punctuation mark, consecutive spaces, leading spaces, trailing spaces, tabs, newlines (`\n`, `\r\n`), blank lines, multiple paragraphs, and Gujarati/UTF-8 Unicode content without altering or normalizing whitespace.

---

## 🌟 Key Architecture & Capabilities

### 1. Five Dedicated Typing Modes
- **Mode A: Exact Paste Mode (Recommended for exact preservation)**:
  Uses safe clipboard injection (`Ctrl+V`) to reproduce multi-paragraph blocks, blank lines, indentation, and complex scripts (such as Gujarati) with 100% fidelity. Safely backs up existing clipboard contents and restores them afterwards.
- **Mode B: Human-Paced Mode**:
  Simulates keyboard input with natural, configurable pace (WPM), micro-timing variance, optional punctuation pauses (`. , ! ? ; :`), and optional paragraph pauses (`\n\n`).
- **Mode C: Fixed-Interval Mode**:
  Provides a predictable, constant delay (e.g. 40ms) between each keystroke.
- **Mode D: Fast Sequential Mode**:
  High-speed sequential keystroke generation for rapid form and text entry.
- **Mode E: Macro Mode**:
  Parses `{ENTER}`, `{TAB}`, `{SPACE}`, `{BACKSPACE}`, and `{DELAY <ms>}` with strict syntax validation, safety bounds (max 300,000ms), and a step-by-step Execution Preview.

### 2. Exact Text Preservation Guarantee
- **No Text Rewriting**: Does not autocorrect, reformat, summarize, translate, or trim text.
- **Whitespace Integrity**: Does not collapse multiple spaces, merge paragraphs, or strip blank lines.
- **Gujarati & UTF-8 Compatibility**: Full compatibility with Unicode code points (`ગુજરાતી લખાણ\n\nબીજો ફકરો`).
- **In-Memory Text Lifecycle**: User text is kept only in memory during the session and discarded upon closing unless the user explicitly chooses to export it.

### 3. Zero Database & 100% Offline Privacy
- **No Database**: Does not require MySQL, MongoDB, PostgreSQL, Redis, or SQLite database servers.
- **Zero Telemetry**: No tracking, analytics SDKs, cloud synchronization, or remote network calls.
- **Standard Windows User Permissions**: Operates with ordinary user rights (`uac_admin=False` in PyInstaller). No UAC prompts, no registry modifications, and no kernel drivers.

### 4. Global Keyboard Shortcuts
- `F6`: Start typing (starts countdown to allow focusing target window)
- `F7`: Pause / Resume typing
- `Escape`: Stop active typing operation
- `Ctrl + Shift + Escape`: Immediate emergency stop

---

## 📂 Project Structure

```
mines.root02/
├── main.py                     # Application entry point and CLI args
├── requirements.txt            # Core dependencies (customtkinter, pynput, pyperclip, etc.)
├── mines.root02.spec           # PyInstaller standalone executable specification
├── version_info.txt            # Windows PE metadata (Product, Company, Description)
├── build.bat                   # Windows 1-click batch build script
├── run_tests.py                # Automated test suite runner (66+ tests)
├── README.md                   # Full documentation & verification checklist
├── LICENSE                     # MIT License
├── assets/
│   ├── icon.ico                # Multi-resolution Windows application icon
│   └── icon.png                # High-resolution PNG logo
├── app/
│   ├── __init__.py             # Application metadata and version (1.1.0)
│   ├── ui.py                   # Windows 11 Fluent style CustomTkinter desktop interface
│   ├── editor.py               # Exact text preservation & non-destructive metrics
│   ├── typing_engine.py        # 7-state thread-safe typing engine (5 modes)
│   ├── hotkeys.py              # Global hotkeys listener and key normalizer
│   ├── clipboard_manager.py    # Clipboard backup, injection, and restoration
│   ├── macro_parser.py         # Macro token parser, validation, and preview
│   ├── settings_manager.py     # Local user settings persistence (no text saved)
│   └── safety.py               # Input validation and Windows UIPI security guidance
├── data/
│   ├── settings.json           # User configuration preferences (auto-created)
│   └── snippets.json           # Saved text snippets
└── tests/
    ├── test_text_preservation.py   # 16 tests verifying exact preservation & Gujarati
    ├── test_macro_parser.py        # 10 tests for macro parsing and error handling
    ├── test_typing_state.py        # 6 tests for state machine & all 5 modes
    ├── test_clipboard.py           # 3 tests for clipboard backup and restore
    ├── test_safety.py              # 5 tests for input validation and UIPI
    ├── test_settings_manager.py    # 3 tests for settings persistence
    ├── test_snippet_manager.py     # 7 tests for snippets CRUD
    ├── test_typing_engine.py       # 4 tests for timing & cancellation
    └── test_bugs_regression.py     # 12 regression tests for start/pause/reset lifecycle
```

---

## 🧪 Automated Test Verification

Run the test suite using Python's built-in `unittest` runner:
```bash
python run_tests.py
```

### Results:
```
============================================================
 mines.root02 - Automated Test Suite Execution
============================================================
...
Ran 66 tests in 14.3s
Status: PASSED (66 / 66 tests passed, 0 failures, 0 errors)
============================================================
```

---

## 🚀 Running in Development Mode

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run automated tests
python run_tests.py

# 3. Launch desktop application
python main.py
```

---

## 📦 Building the Standalone Windows Executable (`mines.root02.exe`)

The standalone `.exe` bundles Python, CustomTkinter, and all dependencies so end users do **not** need Python installed.

### Executable Properties:
- **Product Name**: mines.root02
- **File Description**: mines.root02 Auto Typer
- **Product Version**: 1.1.0
- **Developer / Publisher**: Minesh Rathva
- **Internal Name**: mines.root02

### Option A: Using the 1-Click Batch Script
Double-click `build.bat` in Windows Explorer, or execute in Command Prompt:
```cmd
build.bat
```

### Option B: Using PyInstaller Directly
```bash
pip install pyinstaller
python -m PyInstaller mines.root02.spec --noconfirm --clean
```
The output executable will be created at `dist\mines.root02.exe`.

---

## 📋 Windows 10 & 11 Manual Verification Checklist

| Test Item | Verification Method | Expected Result |
| :--- | :--- | :--- |
| **Standard User Launch** | Double-click `mines.root02.exe` on standard Windows account | Starts immediately without UAC elevation prompt |
| **Exact Paste Multi-Paragraph** | Paste multi-paragraph Ayurveda text with blank lines; run `Mode A: Exact Paste` into Notepad | Every paragraph and blank line is reproduced exactly |
| **Gujarati Text Entry** | Type `ગુજરાતી લખાણ\n\nબીજો ફકરો`; run in Notepad | Text is typed without truncation or font corruption |
| **Fixed-Interval Mode** | Set fixed interval (e.g. 50ms); run in editor | Keystrokes type out with predictable cadence |
| **Human-Paced Mode** | Enable punctuation and paragraph pauses | Hesitates naturally after periods/commas and paragraphs |
| **Macro TAB Navigation** | Paste `Name{TAB}email@domain.com{ENTER}` in Macro Mode | Advances between form inputs automatically |
| **Pause & Resume** | Press `F7` during active typing; press `F7` again | Typing freezes instantly without dropped chars; resumes smoothly |
| **Emergency Stop** | Press `Ctrl+Shift+Escape` | Typing terminates immediately; simulated modifier keys released |
| **Light & Dark Theme** | Toggle theme in settings | Switches smoothly between Windows 11 Dark and Light styles |
| **UIPI Security Check** | Attempt typing into an Administrator Command Prompt | Input is blocked by Windows UIPI; app logs informative explanation |

---

## 📄 License & Attribution
This application is distributed under the [MIT License](LICENSE).
mines.root02 is developed and maintained by **mines.root02**.
Foundational components and original base code are attributed to the open source contributors under the MIT License.
