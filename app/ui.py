"""
mines.root02 — Desktop Auto Typer Application for Windows.
Main UI Module built with CustomTkinter.
Premium Dark Theme: Deep Space Navy, Electric Blue, and Cyan visual identity.
Fully responsive architecture: intelligent reflow for compact, standard, and 4K displays.
Strict text-preservation guarantees: 100% fidelity for Gujarati, UTF-8, whitespace, and newlines.
Robust window state management preventing minimize, maximize, and resize layout glitches.
"""

import ctypes
import logging
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger("mines.root02.UI")

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    Image = None
    ImageTk = None

def get_asset_path(filename: str) -> Path:
    """Resolves asset file paths for both development and PyInstaller bundled environments."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parent.parent
    p = base_dir / "assets" / filename
    if p.exists():
        return p
    return base_dir / filename

try:
    import tkinter as tk
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
    HAS_CTK = True
except ImportError:
    HAS_CTK = False
    ctk = None
    tk = None

from app.editor import calculate_metrics, read_text_file, write_text_file
from app.macro_parser import parse_macro, generate_macro_preview, MacroParseError
from app.safety import validate_typing_request, explain_windows_uipi_limitation
from app.settings_manager import SettingsManager, AppSettings
from app.snippet_manager import SnippetManager, Snippet
from app.statistics_manager import StatisticsManager
from app.typing_engine import TypingEngine, TypingState, TypingMode, EngineConfig
from app.hotkeys import HotkeyManager

# =============================================================================
# mines.root02 Premium Dark Theme Tokens (Black / Navy / Electric Blue / Cyan)
# Visual Identity synchronized with mines.root02 Logo & UI/UX Pro Max guidelines
# =============================================================================
COLOR_APP_BG = "#050914"           # Deep space navy window workspace
COLOR_SIDEBAR_BG = "#050811"       # Darkest navy sidebar background
COLOR_HEADER_BG = "#060A14"        # Top header bar background
COLOR_TOOLBAR_BG = "#091120"       # Action toolbar background
COLOR_CARD_BG = "#081122"          # Elevated navy cards & container panels
COLOR_CARD_BG_ALT = "#0C162A"      # Secondary card / input background
COLOR_BORDER = "#16253F"           # Structural border
COLOR_BORDER_FOCUS = "#0284C7"     # Focused / active border (Electric Blue)
COLOR_BORDER_CYAN = "#0284C7"      # High-emphasis cyan accent border (Editor frame)

COLOR_TEXT_PRIMARY = "#F8FAFC"     # Pure high-contrast white-slate text
COLOR_TEXT_SECONDARY = "#94A3B8"   # Crisp slate blue secondary text
COLOR_TEXT_MUTED = "#64748B"       # Muted caption & guideline text
COLOR_CYAN_ACCENT = "#38BDF8"      # Signature mines.root02 Cyan accent
COLOR_ELECTRIC_BLUE = "#0284C7"    # Electric Blue brand highlight

# Interactive Button Tokens
COLOR_BTN_PRIMARY_BG = "#0284C7"   # Primary brand action button (Cyan/Blue pill)
COLOR_BTN_PRIMARY_HOVER = "#0369A1"# Primary hover
COLOR_BTN_PRIMARY_TEXT = "#FFFFFF" # Primary text
COLOR_BTN_SECONDARY_BG = "#0D172A" # Dark navy secondary button
COLOR_BTN_SECONDARY_BORDER = "#1E3250"
COLOR_BTN_SECONDARY_HOVER = "#162642"
COLOR_BTN_SECONDARY_TEXT = "#F1F5F9"

# Navigation Tokens
COLOR_NAV_SELECTED_BG = "#0284C7"  # Active sidebar nav pill
COLOR_NAV_SELECTED_TEXT = "#FFFFFF"# Active text
COLOR_NAV_HOVER_BG = "#0E1B33"     # Hover sidebar item

# Status & Feedback Tokens (Dark elevated surfaces with glowing text)
COLOR_SUCCESS = "#10B981"          # Emerald green
COLOR_SUCCESS_BG = "#062E24"       # Deep emerald surface
COLOR_SUCCESS_BORDER = "#059669"

COLOR_WARNING = "#F59E0B"          # Amber / gold
COLOR_WARNING_BG = "#301A03"       # Deep amber surface
COLOR_WARNING_BORDER = "#633507"

COLOR_DANGER = "#EF4444"           # Crimson red
COLOR_DANGER_BG = "#2E0A0E"        # Deep red surface
COLOR_DANGER_BORDER = "#5C141C"

COLOR_CYAN_STATUS = "#38BDF8"      # Cyan status
COLOR_CYAN_STATUS_BG = "#07192C"   # Cyan badge surface
COLOR_CYAN_STATUS_BORDER = "#0891B2"

COLOR_DISABLED_BG = "#0A1324"      # Inactive / disabled surface
COLOR_DISABLED_TEXT = "#475569"    # Inactive text
COLOR_DISABLED_BORDER = "#16253F"

# =============================================================================
# Layout, Spacing, Sizing, and Typography Tokens (Centralized Design System)
# Windows 11 Fluent Spacing Scale: 2px, 4px, 8px, 12px, 16px, 24px
# SINGLE SOURCE OF TRUTH FOR ALL SPACING, SIZING, AND FONT CONSTANTS
# =============================================================================
# 1. Spacing Scale (Pixels)
GAP_2XS = 2             # Micro spacing (sub-element gaps, borders)
GAP_XS = 4              # Extra-small spacing (tight button pairs, compact margins)
GAP_SM = 8              # Small spacing (standard gap between controls/buttons in a row)
GAP_MD = 12             # Medium spacing (inter-card spacing, row gaps)
GAP_LG = 16             # Large spacing (card internal padding, section margins)
GAP_XL = 24             # Extra-large spacing (major section dividers, outer margins)

# 2. Container Padding
PAD_CARD = 16           # Standard internal padding for cards and panels
PAD_CARD_COMPACT = 12   # Compact padding for mini-panels / HUD
PAD_DIALOG = 20         # Dialog / modal window padding

# 3. Component Dimensions (Heights & Widths)
HEIGHT_HEADER = 52      # Header bar height
HEIGHT_FOOTER = 30      # Footer status bar height
HEIGHT_TOOLBAR = 44     # Standard toolbar height
HEIGHT_BTN_PRIMARY = 36 # Primary action button height (Start Typing, Save Settings)
HEIGHT_BTN_SECONDARY = 32 # Secondary action buttons (Pause, Stop, Import, Export, Add)
HEIGHT_BTN_TOOLBAR = 28 # Compact toolbar buttons (Paste, Clear, Preview, Logs)
HEIGHT_BTN_MINI = 24    # HUD / Pill buttons
HEIGHT_INPUT = 32       # Entry fields and option menus
HEIGHT_SLIDER = 16      # Sliders
WIDTH_LABEL_COL = 180   # Aligned width for settings labels

# 4. Corner Radii (Windows 11 Fluent Geometry)
RADIUS_WINDOW = 12      # Main containers and editor box
RADIUS_CARD = 10        # Cards, panels, modal dialogs
RADIUS_CARD_SM = 8      # Sub-cards, grouped items
RADIUS_BTN_PRIMARY = 18 # Pill shape for primary action
RADIUS_BTN_SECONDARY = 8 # Standard rounded rectangle for secondary actions
RADIUS_BTN_TOOLBAR = 6  # Toolbar and micro buttons
RADIUS_BTN_PILL = 14    # Status pills
RADIUS_INPUT = 8        # Text entries and dropdowns
RADIUS_BADGE = 6        # Badges and metrics tags

# 5. Typography Scale (Consistent Font Hierarchy)
FONT_HERO_TITLE = ("Segoe UI", 22, "bold")
FONT_PAGE_TITLE = ("Segoe UI", 18, "bold")
FONT_SECTION_HEADER = ("Segoe UI", 13, "bold")
FONT_CARD_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL_BOLD = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 11)
FONT_BODY_MUTED = ("Segoe UI", 10)
FONT_MICRO = ("Segoe UI", 9)
FONT_MONO_BODY = ("Consolas", 12)
FONT_MONO_COMPACT = ("Consolas", 10)
FONT_MONO_TOKEN = ("Consolas", 9, "bold")


class FloatingHUD(ctk.CTkToplevel):
    """
    Minimal, draggable, always-on-top HUD overlay during typing sessions.
    Shows progress bar, current speed, character count, and time remaining.
    """
    def __init__(self, parent, on_pause=None, on_stop=None):
        super().__init__(parent)
        self.title("mines.root02 HUD")
        self.attributes("-topmost", True)
        self.overrideredirect(True)
        self.configure(fg_color="#071224")
        self.geometry("340x112+50+50")
        self.resizable(False, False)

        self._on_pause = on_pause
        self._on_stop = on_stop
        self._drag_data = {"x": 0, "y": 0}

        # Make draggable
        self.bind("<ButtonPress-1>", self._start_drag)
        self.bind("<B1-Motion>", self._on_drag)

        # Internal border frame
        hud_box = ctk.CTkFrame(self, fg_color="#0B192E", border_width=1, border_color="#0284C7", corner_radius=RADIUS_CARD)
        hud_box.pack(fill="both", expand=True, padx=GAP_2XS, pady=GAP_2XS)
        hud_box.bind("<ButtonPress-1>", self._start_drag)
        hud_box.bind("<B1-Motion>", self._on_drag)

        # Top row: title, speed, status
        top_row = ctk.CTkFrame(hud_box, fg_color="transparent")
        top_row.pack(fill="x", padx=PAD_CARD_COMPACT, pady=(GAP_SM, GAP_XS))
        top_row.bind("<ButtonPress-1>", self._start_drag)
        top_row.bind("<B1-Motion>", self._on_drag)

        self.lbl_title = ctk.CTkLabel(top_row, text="mines.root02", font=FONT_LABEL_BOLD, text_color="#38BDF8")
        self.lbl_title.pack(side="left")

        self.lbl_speed = ctk.CTkLabel(top_row, text="65 WPM", font=FONT_LABEL_BOLD, text_color="#FFFFFF", fg_color="#0284C7", corner_radius=RADIUS_BADGE, padx=GAP_SM, pady=GAP_2XS)
        self.lbl_speed.pack(side="right")

        self.lbl_status = ctk.CTkLabel(top_row, text="TYPING", font=("Segoe UI", 10, "bold"), text_color="#10B981")
        self.lbl_status.pack(side="right", padx=GAP_SM)

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(hud_box, height=8, corner_radius=4, progress_color="#0284C7", fg_color="#1E293B")
        self.progress_bar.set(0.0)
        self.progress_bar.pack(fill="x", padx=PAD_CARD_COMPACT, pady=GAP_XS)

        # Stats info & mini buttons
        bot_row = ctk.CTkFrame(hud_box, fg_color="transparent")
        bot_row.pack(fill="x", padx=PAD_CARD_COMPACT, pady=(GAP_XS, GAP_SM))

        self.lbl_stats = ctk.CTkLabel(bot_row, text="0 / 0 (ETA: 0s)", font=FONT_BODY_MUTED, text_color="#94A3B8")
        self.lbl_stats.pack(side="left")

        btn_stop = ctk.CTkButton(bot_row, text="Stop (ESC)", width=72, height=HEIGHT_BTN_MINI, font=("Segoe UI", 10, "bold"), fg_color="#EF4444", hover_color="#DC2626", text_color="#FFFFFF", corner_radius=RADIUS_BTN_TOOLBAR, command=self._on_stop)
        btn_stop.pack(side="right", padx=(GAP_XS, 0))

        self.btn_pause = ctk.CTkButton(bot_row, text="Pause (F7)", width=72, height=HEIGHT_BTN_MINI, font=("Segoe UI", 10, "bold"), fg_color="#1E293B", hover_color="#334155", text_color="#FFFFFF", corner_radius=RADIUS_BTN_TOOLBAR, command=self._on_pause)
        self.btn_pause.pack(side="right", padx=GAP_XS)

    def _start_drag(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _on_drag(self, event):
        x = self.winfo_x() - self._drag_data["x"] + event.x
        y = self.winfo_y() - self._drag_data["y"] + event.y
        self.geometry(f"+{x}+{y}")

    def update_hud(self, current: int, total: int, speed_text: str, eta_sec: float, state_name: str = "TYPING"):
        try:
            if not self.winfo_exists():
                return
            if total > 0:
                pct = min(1.0, current / total)
                self.progress_bar.set(pct)
            eta_str = f"{eta_sec:.1f}s" if eta_sec > 0 else "0s"
            self.lbl_stats.configure(text=f"{current} / {total} (ETA: {eta_str})")
            self.lbl_speed.configure(text=speed_text)
            self.lbl_status.configure(text=state_name)
            if state_name == "PAUSED":
                self.btn_pause.configure(text="Resume (F7)")
                self.lbl_status.configure(text_color="#F59E0B")
            else:
                self.btn_pause.configure(text="Pause (F7)")
                self.lbl_status.configure(text_color="#10B981")
        except Exception:
            pass


class AutoTyperApp:
    """
    Main desktop application window and UI controller for mines.root02.
    Fully responsive layout supporting compact, standard, and 4K displays.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.settings_mgr = SettingsManager(data_dir=data_dir)
        self.snippet_mgr = SnippetManager(data_dir=data_dir)
        self.stats_mgr = StatisticsManager(data_dir=data_dir)

        # Typing engine
        self.engine = TypingEngine(
            on_state_change=self._thread_safe_state_change,
            on_progress=self._thread_safe_progress,
            on_finished=self._thread_safe_finished,
        )

        # Hotkeys
        self.hotkeys = HotkeyManager(
            on_start=self._on_hotkey_start,
            on_toggle_pause=self._on_hotkey_toggle_pause,
            on_stop=self._on_hotkey_stop,
            on_emergency_stop=self._on_hotkey_emergency_stop,
            on_speed_up=self._on_hotkey_speed_up,
            on_speed_down=self._on_hotkey_speed_down,
        )

        self.root = None
        self._hud = None
        self._current_view = "editor"
        self._ui_queue = queue.Queue()
        self._is_alive = True
        self._was_minimized = False
        self._after_id = None
        self._resize_after_id = None
        self._ui_initialized = False
        self._responsive_mode = "wide"  # "wide" (>=920px) or "compact" (<920px)

        if HAS_CTK:
            self._setup_window()
            self._build_ui()
            self._ui_initialized = True
            # Apply Windows immersive dark titlebar
            self._apply_titlebar_theme()
            self._center_window()
            if self.settings_mgr.settings.start_minimized:
                self.root.iconify()
            else:
                self.root.lift()
                self.root.focus_force()
            # Bind Configure event only after UI widgets are constructed and window is visible
            self.root.bind("<Configure>", self._on_window_configure)
            self._register_hotkeys()
            self._schedule_queue_processing()

    def _setup_window(self):
        # Configure CustomTkinter dark appearance
        theme_mode = self.settings_mgr.settings.theme if self.settings_mgr.settings.theme in ("light", "dark", "system") else "dark"
        ctk.set_appearance_mode(theme_mode)
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title("mines.root02 — Auto Typer")
        self.root.configure(fg_color=COLOR_APP_BG)

        # Responsive minimum window size (allows small windows and large displays)
        w = max(760, self.settings_mgr.settings.window_width)
        h = max(520, self.settings_mgr.settings.window_height)
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(760, 520)

        # Bind window map event for restore
        self.root.bind("<Map>", self._on_window_map)

        # Configure dedicated Windows taskbar grouping
        if sys.platform == "win32":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mines.root02.autotyper.1.1")
            except Exception as e:
                logger.debug("Could not set AppUserModelID: %s", e)

        # Set application window and taskbar icons
        ico_path = get_asset_path("icon.ico")
        if ico_path.exists():
            try:
                self.root.iconbitmap(str(ico_path))
            except Exception as e:
                logger.debug("Could not set iconbitmap: %s", e)

        png_path = get_asset_path("icon.png")
        if png_path.exists():
            try:
                self._icon_photo = tk.PhotoImage(file=str(png_path))
                self.root.iconphoto(True, self._icon_photo)
            except Exception as e:
                logger.debug("Could not set iconphoto: %s", e)

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _apply_titlebar_theme(self):
        """Applies Windows 10/11 immersive dark/light mode attribute to native window titlebar."""
        if sys.platform == "win32" and self.root:
            try:
                self.root.update_idletasks()
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
                theme_mode = self.settings_mgr.settings.theme
                is_dark = (theme_mode == "dark") or (theme_mode == "system" and ctk.get_appearance_mode().lower() == "dark")
                val = ctypes.c_int(1 if is_dark else 0)
                res = ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
                if res != 0:
                    ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
            except Exception as e:
                logger.debug("DwmSetWindowAttribute titlebar error: %s", e)

    def _center_window(self):
        """Centers window on primary screen."""
        try:
            self.root.update_idletasks()
            w = max(760, self.settings_mgr.settings.window_width)
            h = max(520, self.settings_mgr.settings.window_height)
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x = max(0, (sw - w) // 2)
            y = max(0, (sh - h) // 2)
            self.root.geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            pass

    def _on_window_map(self, event):
        """Restore handler: clean state synchronization on unminimize."""
        if not getattr(self, "_ui_initialized", False):
            return
        if event.widget == self.root:
            if getattr(self, "_was_minimized", False):
                self._was_minimized = False

    def _on_window_configure(self, event):
        """Configure handler: tracks iconic state transitions and debounces responsive layout updates."""
        if not getattr(self, "_ui_initialized", False) or event.widget != self.root:
            return

        try:
            st = self.root.state()
            if st == "iconic":
                self._was_minimized = True
                return
            elif getattr(self, "_was_minimized", False) and st in ("normal", "zoomed"):
                self._was_minimized = False
        except Exception:
            pass

        # Debounce window geometry events to eliminate resize stutter and event storms
        w = event.width
        h = event.height
        if w > 200:  # Valid geometry event
            if self._resize_after_id is not None:
                try:
                    self.root.after_cancel(self._resize_after_id)
                except Exception:
                    pass
            self._resize_after_id = self.root.after(35, lambda: self._handle_window_resize(w, h))

    def _handle_window_resize(self, width: int, height: int):
        """Processes debounced window resize without freezing the UI thread."""
        self._resize_after_id = None
        if not self._is_alive or not self.root:
            return

        if width < 880:
            target_mode = "compact"
        elif width < 1260:
            target_mode = "medium"
        else:
            target_mode = "wide"

        if target_mode != self._responsive_mode:
            self._responsive_mode = target_mode
            self._apply_responsive_layout(width, height)
        elif getattr(self, "_current_view", None) == "about":
            self._update_about_wraplength()

    def _apply_responsive_layout(self, width: int, height: int):
        """Intelligently reflows controls and toolbars across compact, medium, and wide viewports."""
        if width < 880:
            self._responsive_mode = "compact"
        elif width < 1260:
            self._responsive_mode = "medium"
        else:
            self._responsive_mode = "wide"
        mode = self._responsive_mode

        # 1. Header subtitle & version badge adaptation
        if hasattr(self, "header_version_badge"):
            if width < 840:
                self.header_version_badge.pack_forget()
            else:
                self.header_version_badge.pack(side="left")

        # 2. Editor Toolbar reflow
        if hasattr(self, "toolbar") and hasattr(self, "toolbar_doc_frame") and hasattr(self, "toolbar_macro_frame") and hasattr(self, "toolbar_preview_frame"):
            self.toolbar_doc_frame.pack_forget()
            self.toolbar_macro_frame.pack_forget()
            self.toolbar_preview_frame.pack_forget()

            if mode == "compact":
                # 3 tiers: Document Actions Row 1, Macro Tokens Row 2, Preview Button Row 3
                self.toolbar.configure(height=106)
                self.toolbar_doc_frame.pack(side="top", fill="x", padx=GAP_SM, pady=(GAP_XS, GAP_2XS))
                self.toolbar_macro_frame.pack(side="top", fill="x", padx=GAP_SM, pady=GAP_2XS)
                self.toolbar_preview_frame.pack(side="top", fill="x", padx=GAP_SM, pady=(GAP_2XS, GAP_XS))
                if hasattr(self, "btn_paste"):
                    self.btn_paste.configure(text="📋 Paste")
            elif mode == "medium":
                # 2 tiers: Document Actions on Row 1, Tokens + Preview on Row 2
                self.toolbar.configure(height=74)
                self.toolbar_doc_frame.pack(side="top", fill="x", padx=GAP_SM, pady=(GAP_XS, GAP_2XS))
                self.toolbar_macro_frame.pack(side="left", padx=GAP_SM, pady=(GAP_2XS, GAP_XS))
                self.toolbar_preview_frame.pack(side="right", padx=(GAP_XS, GAP_SM), pady=(GAP_2XS, GAP_XS))
                if hasattr(self, "btn_paste"):
                    self.btn_paste.configure(text="📋 Paste Clipboard")
            else:
                # 1 tier: Full horizontal strip across viewport
                self.toolbar.configure(height=HEIGHT_TOOLBAR)
                self.toolbar_doc_frame.pack(side="left", padx=GAP_SM, pady=GAP_SM)
                self.toolbar_preview_frame.pack(side="right", padx=(GAP_XS, GAP_SM), pady=GAP_SM)
                self.toolbar_macro_frame.pack(side="right", padx=GAP_SM, pady=GAP_SM)
                if hasattr(self, "btn_paste"):
                    self.btn_paste.configure(text="📋 Paste Clipboard")

        # 3. Controls Panel reflow
        if hasattr(self, "controls_panel") and hasattr(self, "btn_actions_frame") and hasattr(self, "progress_strip"):
            self.btn_actions_frame.grid_forget()
            self.progress_strip.grid_forget()

            if width < 1180:
                # Two-tier control rows: selectors on row 0, action buttons full width on row 1
                self.btn_actions_frame.grid(row=1, column=0, columnspan=8, sticky="ew", padx=GAP_LG, pady=(GAP_XS, GAP_SM))
                self.btn_start.pack_forget()
                self.btn_pause.pack_forget()
                self.btn_stop.pack_forget()
                self.btn_start.pack(side="left", fill="x", expand=True, padx=(0, GAP_XS))
                self.btn_pause.pack(side="left", fill="x", expand=True, padx=GAP_XS)
                self.btn_stop.pack(side="left", fill="x", expand=True, padx=(GAP_XS, 0))

                self.progress_strip.grid(row=2, column=0, columnspan=8, sticky="ew", padx=GAP_LG, pady=(0, GAP_MD))
            else:
                # Single-tier control row: selectors left, action buttons right
                self.btn_actions_frame.grid(row=0, column=7, padx=GAP_LG, pady=GAP_MD, sticky="e")
                self.btn_start.pack_forget()
                self.btn_pause.pack_forget()
                self.btn_stop.pack_forget()
                self.btn_start.pack(side="left", padx=GAP_XS)
                self.btn_pause.pack(side="left", padx=GAP_XS)
                self.btn_stop.pack(side="left", padx=GAP_XS)

                self.progress_strip.grid(row=1, column=0, columnspan=8, sticky="ew", padx=GAP_LG, pady=(0, GAP_MD))

        # 4. Metrics strip label adaptation
        if hasattr(self, "label_guarantee"):
            if width < 860:
                self.label_guarantee.configure(text="🛡️ UTF-8 & Gujarati Guaranteed")
            else:
                self.label_guarantee.configure(text="🛡️ Exact Preservation • Gujarati & UTF-8 Supported")

        # 5. Snippets View adaptation
        if hasattr(self, "snippet_search_entry") and hasattr(self, "btn_snippet_add"):
            if width < 960:
                self.btn_snippet_add.configure(text="➕ New", width=75)
                self.btn_snippet_import.configure(text="📥 Import", width=80)
                self.btn_snippet_export.configure(text="📤 Export", width=80)
                self.snippet_search_entry.configure(width=140)
            else:
                self.btn_snippet_add.configure(text="➕ New Snippet", width=120)
                self.btn_snippet_import.configure(text="📥 Import JSON", width=105)
                self.btn_snippet_export.configure(text="📤 Export JSON", width=105)
                self.snippet_search_entry.configure(width=210)

        # 6. Stats Cards reflow
        if hasattr(self, "stat_card_frames") and hasattr(self, "btn_reset_stats"):
            cols = 2 if width < 960 else 3
            for i, card in enumerate(self.stat_card_frames):
                r = 1 + (i // cols)
                c = i % cols
                card.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            reset_row = 1 + ((len(self.stat_card_frames) + cols - 1) // cols)
            self.btn_reset_stats.grid(row=reset_row, column=0, sticky="w", padx=6, pady=16)

        # 7. About View wraplength adaptation (only updated if currently viewing About)
        if getattr(self, "_current_view", None) == "about":
            if hasattr(self, "_update_about_wraplength"):
                self._update_about_wraplength(max(300, width - 240))
            elif hasattr(self, "lbl_about"):
                self.lbl_about.configure(wraplength=max(320, width - 260))

    def _refresh_ctk_canvases(self, parent):
        """Recursively redraws CTk widgets to guarantee clean canvas geometry on restore."""
        try:
            for child in parent.winfo_children():
                if hasattr(child, "_draw"):
                    try:
                        child._draw(no_color_updates=True)
                    except TypeError:
                        try:
                            child._draw()
                        except Exception:
                            pass
                    except Exception:
                        pass
                self._refresh_ctk_canvases(child)
        except Exception:
            pass

    def _build_ui(self):
        # Master grid layout with explicit weights and dimensions
        self.root.grid_columnconfigure(0, weight=0, minsize=190)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=0, minsize=52)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_rowconfigure(2, weight=0, minsize=30)

        # 1. Header Bar
        self._build_header()

        # 2. Sidebar Navigation
        self._build_sidebar()

        # 3. Main Content Container
        self.content_frame = ctk.CTkFrame(self.root, corner_radius=0, fg_color="transparent")
        self.content_frame.grid(row=1, column=1, sticky="nsew", padx=GAP_MD, pady=GAP_MD)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # 4. Footer Bar
        self._build_footer()

        # Build view frames
        self._build_editor_view()
        self._build_snippets_view()
        self._build_stats_view()
        self._build_shortcuts_view()
        self._build_settings_view()
        self._build_logs_view()
        self._build_about_view()

        # Show initial view
        self._switch_view("editor")

        # Initial responsive layout pass based on configured geometry
        init_w = max(760, self.settings_mgr.settings.window_width)
        init_h = max(520, self.settings_mgr.settings.window_height)
        self._apply_responsive_layout(init_w, init_h)

    def _build_header(self):
        header = ctk.CTkFrame(
            self.root,
            height=HEIGHT_HEADER,
            corner_radius=0,
            fg_color=COLOR_HEADER_BG,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        # App branding with official logo
        brand_frame = ctk.CTkFrame(header, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # Official Logo integration
        logo_loaded = False
        png_path = get_asset_path("icon.png")
        if HAS_PIL and png_path.exists():
            try:
                pil_logo = Image.open(png_path)
                self.header_logo_img = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(30, 30))
                self.header_logo_label = ctk.CTkLabel(brand_frame, text="", image=self.header_logo_img)
                self.header_logo_label.pack(side="left", padx=(0, GAP_SM))
                logo_loaded = True
            except Exception as e:
                logger.debug("Could not render logo in header: %s", e)

        if not logo_loaded:
            # Fallback monogram badge with lowercase "mr"
            monogram = ctk.CTkLabel(
                brand_frame,
                text="mr",
                font=("Segoe UI", 12, "bold"),
                text_color="#FFFFFF",
                fg_color=COLOR_BTN_PRIMARY_BG,
                corner_radius=RADIUS_BADGE,
                width=28,
                height=28,
            )
            monogram.pack(side="left", padx=(0, GAP_SM))

        title_label = ctk.CTkLabel(
            brand_frame,
            text="mines.root02",
            font=("Segoe UI", 15, "bold"),
            text_color="#FFFFFF",
        )
        title_label.pack(side="left", padx=(0, GAP_SM))

        subtitle_label = ctk.CTkLabel(
            brand_frame,
            text="Auto Typer",
            font=("Segoe UI", 13, "bold"),
            text_color=COLOR_CYAN_ACCENT,
        )
        subtitle_label.pack(side="left", padx=(0, GAP_MD))

        self.header_version_badge = ctk.CTkLabel(
            brand_frame,
            text="v1.1.0 • Desktop Edition",
            font=FONT_BODY,
            text_color=COLOR_TEXT_SECONDARY,
            fg_color="#0C162A",
            border_width=1,
            border_color="#1E3A5F",
            corner_radius=RADIUS_CARD,
            padx=GAP_MD,
            pady=GAP_XS,
        )
        self.header_version_badge.pack(side="left")

        # Status Pill matching reference design
        self.status_pill = ctk.CTkLabel(
            header,
            text="● IDLE",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_SUCCESS,
            fg_color=COLOR_SUCCESS_BG,
            border_width=1,
            border_color=COLOR_SUCCESS_BORDER,
            corner_radius=RADIUS_BTN_PILL,
            padx=GAP_LG,
            pady=GAP_XS,
        )
        self.status_pill.grid(row=0, column=1, padx=GAP_LG, pady=GAP_SM, sticky="e")

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self.root,
            width=200,
            corner_radius=0,
            fg_color=COLOR_SIDEBAR_BG,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(9, weight=1)

        nav_header = ctk.CTkLabel(
            self.sidebar,
            text="NAVIGATION",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        nav_header.grid(row=0, column=0, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        nav_items = [
            ("editor", "📝 Text Editor"),
            ("snippets", "📑 Saved Snippets"),
            ("stats", "📊 Session Stats"),
            ("shortcuts", "⌨️ Hotkeys"),
            ("settings", "⚙️ Settings"),
            ("logs", "📜 Activity Log"),
            ("about", "ℹ️ About & Security"),
        ]

        self.nav_buttons = {}
        for idx, (view_id, label) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                anchor="w",
                font=("Segoe UI", 12),
                height=34,
                fg_color="transparent",
                text_color=COLOR_TEXT_SECONDARY,
                hover_color=COLOR_NAV_HOVER_BG,
                corner_radius=RADIUS_CARD_SM,
                command=lambda v=view_id: self._switch_view(v),
            )
            btn.grid(row=idx, column=0, padx=GAP_SM, pady=GAP_2XS, sticky="ew")
            self.nav_buttons[view_id] = btn

        # Bottom offline privacy card in sidebar matching reference design
        privacy_card = ctk.CTkFrame(
            self.sidebar,
            fg_color="#0A1224",
            corner_radius=RADIUS_CARD,
            border_width=1,
            border_color="#162640",
        )
        privacy_card.grid(row=10, column=0, padx=GAP_SM, pady=GAP_MD, sticky="ew")

        priv_lbl = ctk.CTkLabel(
            privacy_card,
            text="🔒 100% Offline & Private",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_SUCCESS,
            anchor="w",
        )
        priv_lbl.pack(padx=GAP_MD, pady=(GAP_SM, GAP_2XS), anchor="w")

        priv_desc = ctk.CTkLabel(
            privacy_card,
            text="No cloud, zero telemetry.\nStandard user privileges.",
            font=FONT_MICRO,
            text_color=COLOR_TEXT_MUTED,
            justify="left",
            anchor="w",
        )
        priv_desc.pack(padx=GAP_MD, pady=(0, GAP_SM), anchor="w")

    def _build_footer(self):
        footer = ctk.CTkFrame(
            self.root,
            height=HEIGHT_FOOTER,
            corner_radius=0,
            fg_color="#050811",
            border_width=1,
            border_color=COLOR_BORDER,
        )
        footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        footer.grid_columnconfigure(2, weight=1)

        offline_tag = ctk.CTkLabel(
            footer,
            text="📶 100% Offline",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_SUCCESS,
        )
        offline_tag.grid(row=0, column=0, padx=GAP_LG, pady=GAP_2XS, sticky="w")

        self.footer_mode = ctk.CTkLabel(
            footer,
            text="Mode: Exact Paste Mode",
            font=FONT_BODY_MUTED,
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.footer_mode.grid(row=0, column=1, padx=GAP_MD, pady=GAP_2XS, sticky="w")

        shortcuts_hint = ctk.CTkLabel(
            footer,
            text="Hotkeys: F6 Start | F7 Pause | ESC Stop | Ctrl+Shift+Esc Emergency Stop",
            font=FONT_BODY_MUTED,
            text_color=COLOR_TEXT_MUTED,
        )
        shortcuts_hint.grid(row=0, column=2, padx=GAP_LG, pady=GAP_2XS, sticky="e")

    # =========================================================================
    # Views
    # =========================================================================

    def _build_editor_view(self):
        self.view_editor = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_editor.grid_columnconfigure(0, weight=1)
        self.view_editor.grid_rowconfigure(1, weight=1)

        # Responsive Toolbar Container
        self.toolbar = ctk.CTkFrame(
            self.view_editor,
            fg_color=COLOR_TOOLBAR_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
            height=HEIGHT_TOOLBAR,
        )
        self.toolbar.grid(row=0, column=0, sticky="ew", pady=(0, GAP_SM))

        # 1. Document Action Buttons Frame (Left)
        self.toolbar_doc_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.toolbar_doc_frame.pack(side="left", padx=GAP_SM, pady=GAP_SM)

        self.btn_paste = ctk.CTkButton(
            self.toolbar_doc_frame,
            text="📋 Paste Clipboard",
            width=120,
            height=HEIGHT_BTN_TOOLBAR,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_TOOLBAR,
            font=("Segoe UI", 11, "bold"),
            command=self._paste_clipboard,
        )
        self.btn_paste.pack(side="left", padx=GAP_XS)

        self.btn_clear = ctk.CTkButton(
            self.toolbar_doc_frame,
            text="🗑️ Clear",
            width=65,
            height=HEIGHT_BTN_TOOLBAR,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_TOOLBAR,
            font=("Segoe UI", 11),
            command=self._clear_editor,
        )
        self.btn_clear.pack(side="left", padx=GAP_XS)

        self.btn_import = ctk.CTkButton(
            self.toolbar_doc_frame,
            text="📂 Import",
            width=75,
            height=HEIGHT_BTN_TOOLBAR,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_TOOLBAR,
            font=("Segoe UI", 11),
            command=self._import_txt,
        )
        self.btn_import.pack(side="left", padx=GAP_XS)

        self.btn_export = ctk.CTkButton(
            self.toolbar_doc_frame,
            text="💾 Export",
            width=75,
            height=HEIGHT_BTN_TOOLBAR,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_TOOLBAR,
            font=("Segoe UI", 11),
            command=self._export_txt,
        )
        self.btn_export.pack(side="left", padx=GAP_XS)

        # 2. Macro Tools Frame (Center / Right)
        self.toolbar_macro_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.toolbar_macro_frame.pack(side="right", padx=GAP_SM, pady=GAP_SM)

        self.macro_label = ctk.CTkLabel(
            self.toolbar_macro_frame,
            text="Tokens:",
            font=FONT_LABEL_BOLD,
            text_color=COLOR_TEXT_MUTED,
        )
        self.macro_label.pack(side="left", padx=(GAP_SM, GAP_XS))

        self.macro_token_buttons = []
        token_configs = [
            ("{DELAY 500}", 78),
            ("{ENTER}", 52),
            ("{TAB}", 48),
            ("{CTRL+A}", 58),
            ("{CTRL+C}", 58),
            ("{CTRL+V}", 58),
            ("{REPEAT 2}", 66),
            ("{RANDOM 100-500}", 98),
            ("{DATE}", 48),
            ("{TIME}", 48),
            ("{CLIPBOARD}", 76),
        ]
        for token, token_w in token_configs:
            btn_token = ctk.CTkButton(
                self.toolbar_macro_frame,
                text=token,
                width=token_w,
                height=26,
                font=FONT_MONO_TOKEN,
                fg_color="#07192C",
                border_width=1,
                border_color="#0891B2",
                hover_color="#0D2E4F",
                text_color=COLOR_CYAN_ACCENT,
                corner_radius=13,
                command=lambda t=token: self._insert_macro_token(t),
            )
            btn_token.pack(side="left", padx=GAP_2XS)
            self.macro_token_buttons.append(btn_token)

        # 3. Macro Preview Frame
        self.toolbar_preview_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.toolbar_preview_frame.pack(side="right", padx=(GAP_XS, GAP_SM), pady=GAP_SM)

        self.btn_macro_preview = ctk.CTkButton(
            self.toolbar_preview_frame,
            text="🔍 Preview Macro",
            width=120,
            height=HEIGHT_BTN_TOOLBAR,
            font=("Segoe UI", 11, "bold"),
            fg_color="#0A223C",
            border_width=1,
            border_color="#0284C7",
            hover_color="#0E3054",
            text_color=COLOR_CYAN_ACCENT,
            corner_radius=RADIUS_BTN_TOOLBAR,
            command=self._show_macro_preview,
        )
        self.btn_macro_preview.pack(side="left", padx=GAP_XS)

        # Editor Text Area with Signature Glowing Cyan Border
        editor_box = ctk.CTkFrame(
            self.view_editor,
            fg_color="#060C18",
            border_width=1.5,
            border_color="#0284C7",
            corner_radius=RADIUS_WINDOW,
        )
        editor_box.grid(row=1, column=0, sticky="nsew")
        editor_box.grid_columnconfigure(0, weight=1)
        editor_box.grid_rowconfigure(0, weight=1)

        self.text_editor = ctk.CTkTextbox(
            editor_box,
            font=FONT_MONO_BODY,
            fg_color="#060C18",
            text_color=COLOR_TEXT_PRIMARY,
            wrap="word",
            corner_radius=RADIUS_CARD,
            border_width=0,
        )
        self.text_editor.grid(row=0, column=0, sticky="nsew", padx=GAP_XS, pady=GAP_XS)
        self.text_editor.bind("<KeyRelease>", self._on_text_modified)
        self.text_editor.bind("<ButtonRelease>", self._on_text_modified)
        self.text_editor.bind("<<Paste>>", lambda e: self.root.after(10, self._on_text_modified))
        self.text_editor.bind("<<Cut>>", lambda e: self.root.after(10, self._on_text_modified))
        self.text_editor.bind("<FocusIn>", self._on_text_modified)
        if hasattr(self.text_editor, "_textbox"):
            try:
                self.text_editor._textbox.configure(insertbackground=COLOR_CYAN_ACCENT)
            except Exception:
                pass
            def _on_tk_modified(e=None):
                try:
                    if self.text_editor._textbox.edit_modified():
                        self.text_editor._textbox.edit_modified(False)
                        self._on_text_modified()
                except Exception:
                    pass
            self.text_editor._textbox.bind("<<Modified>>", _on_tk_modified)

        # Editor metrics strip
        metrics_bar = ctk.CTkFrame(
            editor_box,
            fg_color="#060C18",
            height=HEIGHT_BTN_TOOLBAR,
            corner_radius=0,
            border_width=0,
        )
        metrics_bar.grid(row=1, column=0, sticky="ew", padx=GAP_SM, pady=(0, GAP_XS))
        metrics_bar.grid_columnconfigure(0, weight=1)
        metrics_bar.grid_columnconfigure(1, weight=0)

        metrics_counts_frame = ctk.CTkFrame(metrics_bar, fg_color="transparent")
        metrics_counts_frame.grid(row=0, column=0, sticky="w", padx=GAP_SM)

        self.label_char_count = ctk.CTkLabel(
            metrics_counts_frame,
            text="Characters: 0",
            font=FONT_BODY,
            text_color=COLOR_TEXT_MUTED,
        )
        self.label_char_count.pack(side="left", padx=(0, GAP_LG))

        self.label_word_count = ctk.CTkLabel(
            metrics_counts_frame,
            text="Words: 0",
            font=FONT_BODY,
            text_color=COLOR_TEXT_MUTED,
        )
        self.label_word_count.pack(side="left", padx=(0, GAP_LG))

        self.label_line_count = ctk.CTkLabel(
            metrics_counts_frame,
            text="Lines: 0",
            font=FONT_BODY,
            text_color=COLOR_TEXT_MUTED,
        )
        self.label_line_count.pack(side="left")

        self.label_guarantee = ctk.CTkLabel(
            metrics_bar,
            text="🛡️ Exact Preservation · Gujarati & UTF-8 Supported",
            font=FONT_BODY_MUTED,
            text_color=COLOR_CYAN_ACCENT,
        )
        self.label_guarantee.grid(row=0, column=1, sticky="e", padx=GAP_SM)

        # Typing Controls Panel
        self.controls_panel = ctk.CTkFrame(
            self.view_editor,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_WINDOW,
        )
        self.controls_panel.grid(row=2, column=0, sticky="ew", pady=(GAP_SM, 0))
        self.controls_panel.grid_columnconfigure(4, weight=1)

        # Mode selector
        mode_label = ctk.CTkLabel(
            self.controls_panel,
            text="Mode:",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        mode_label.grid(row=0, column=0, padx=(GAP_LG, GAP_XS), pady=GAP_MD, sticky="w")

        self.mode_selector = ctk.CTkOptionMenu(
            self.controls_panel,
            values=[
                "Exact Paste Mode",
                "Human-Paced Mode",
                "Fixed-Interval Mode",
                "Fast Mode",
                "Macro Mode",
            ],
            width=165,
            height=HEIGHT_INPUT,
            fg_color="#070F1E",
            button_color="#0F1F38",
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color="#070F1E",
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color="#0E213D",
            corner_radius=RADIUS_INPUT,
            command=self._on_mode_selected,
        )
        self.mode_selector.set("Exact Paste Mode")
        self.mode_selector.grid(row=0, column=1, padx=GAP_XS, pady=GAP_MD, sticky="w")

        # Countdown selector
        cd_label = ctk.CTkLabel(
            self.controls_panel,
            text="Countdown:",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        cd_label.grid(row=0, column=2, padx=(GAP_MD, GAP_XS), pady=GAP_MD, sticky="w")

        self.countdown_selector = ctk.CTkOptionMenu(
            self.controls_panel,
            values=["0 sec", "2 sec", "3 sec", "5 sec", "10 sec"],
            width=95,
            height=HEIGHT_INPUT,
            fg_color="#070F1E",
            button_color="#0F1F38",
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color="#070F1E",
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color="#0E213D",
            corner_radius=RADIUS_INPUT,
        )
        self.countdown_selector.set("3 sec")
        self.countdown_selector.grid(row=0, column=3, padx=GAP_XS, pady=GAP_MD, sticky="w")

        # Repeat selector
        repeat_label = ctk.CTkLabel(
            self.controls_panel,
            text="Repeat:",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        repeat_label.grid(row=0, column=4, padx=(GAP_MD, GAP_XS), pady=GAP_MD, sticky="w")

        self.repeat_selector = ctk.CTkOptionMenu(
            self.controls_panel,
            values=["1x (Single)", "2x", "3x", "5x", "10x"],
            width=95,
            height=HEIGHT_INPUT,
            fg_color="#070F1E",
            button_color="#0F1F38",
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color="#070F1E",
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color="#0E213D",
            corner_radius=RADIUS_INPUT,
        )
        self.repeat_selector.set("1x (Single)")
        self.repeat_selector.grid(row=0, column=5, padx=GAP_XS, pady=GAP_MD, sticky="w")

        # Dynamic Speed Badge
        self.lbl_speed_badge = ctk.CTkLabel(
            self.controls_panel,
            text="⚡ 65 WPM",
            font=FONT_LABEL_BOLD,
            text_color="#38BDF8",
            fg_color="#07192C",
            border_width=1,
            border_color="#0891B2",
            corner_radius=RADIUS_BADGE,
            padx=GAP_SM,
            pady=GAP_XS,
        )
        self.lbl_speed_badge.grid(row=0, column=6, padx=(GAP_SM, GAP_XS), pady=GAP_MD, sticky="w")

        # Action Buttons Container
        self.btn_actions_frame = ctk.CTkFrame(self.controls_panel, fg_color="transparent")
        self.btn_actions_frame.grid(row=0, column=7, padx=GAP_LG, pady=GAP_MD, sticky="e")
        self.controls_panel.grid_columnconfigure(7, weight=1)

        self.btn_start = ctk.CTkButton(
            self.btn_actions_frame,
            text="▶ Start Typing (F6)",
            font=FONT_CARD_TITLE,
            fg_color=COLOR_DISABLED_BG,
            text_color=COLOR_DISABLED_TEXT,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            width=155,
            height=HEIGHT_BTN_PRIMARY,
            corner_radius=RADIUS_BTN_PRIMARY,
            state="disabled",
            command=self._start_typing,
        )
        self.btn_start.pack(side="left", padx=GAP_XS)

        self.btn_pause = ctk.CTkButton(
            self.btn_actions_frame,
            text="⏸ Pause (F7)",
            font=FONT_BODY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            text_color=COLOR_BTN_SECONDARY_TEXT,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            width=105,
            height=HEIGHT_BTN_SECONDARY,
            corner_radius=RADIUS_BTN_SECONDARY,
            state="disabled",
            command=self._toggle_pause,
        )
        self.btn_pause.pack(side="left", padx=GAP_XS)

        self.btn_stop = ctk.CTkButton(
            self.btn_actions_frame,
            text="⏹ Stop (ESC)",
            font=FONT_BODY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            text_color=COLOR_BTN_SECONDARY_TEXT,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_DANGER_BG,
            width=105,
            height=HEIGHT_BTN_SECONDARY,
            corner_radius=RADIUS_BTN_SECONDARY,
            state="disabled",
            command=self._stop_typing,
        )
        self.btn_stop.pack(side="left", padx=GAP_XS)

        # Progress Strip
        self.progress_strip = ctk.CTkFrame(self.controls_panel, fg_color="transparent")
        self.progress_strip.grid(row=1, column=0, columnspan=5, sticky="ew", padx=GAP_LG, pady=(0, GAP_MD))
        self.progress_strip.grid_columnconfigure(0, weight=1)
        self.progress_strip.grid_columnconfigure(1, weight=0)

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_strip,
            fg_color="#132238",
            progress_color=COLOR_CYAN_ACCENT,
            corner_radius=3,
            height=6,
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, GAP_XS))

        self.progress_status_label = ctk.CTkLabel(
            self.progress_strip,
            text="Ready. Enter or paste text, select mode, and press Start.",
            font=FONT_BODY,
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w",
        )
        self.progress_status_label.grid(row=1, column=0, sticky="w")

        self.progress_counter_label = ctk.CTkLabel(
            self.progress_strip,
            text="0 / 0 chars (0%)",
            font=FONT_BODY,
            text_color=COLOR_TEXT_SECONDARY,
            anchor="e",
        )
        self.progress_counter_label.grid(row=1, column=1, sticky="e")

        # Initial metrics and button state sync
        self._on_text_modified()

    def _build_snippets_view(self):
        self.view_snippets = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_snippets.grid_columnconfigure(0, weight=1)
        self.view_snippets.grid_rowconfigure(2, weight=1)

        # Top Bar
        top_bar = ctk.CTkFrame(
            self.view_snippets,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
            height=46,
        )
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, GAP_MD))

        self.btn_snippet_add = ctk.CTkButton(
            top_bar,
            text="➕ New Snippet",
            width=120,
            height=HEIGHT_BTN_SECONDARY,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=FONT_LABEL_BOLD,
            command=self._open_new_snippet_modal,
        )
        self.btn_snippet_add.pack(side="left", padx=GAP_SM, pady=GAP_SM)

        self.btn_snippet_import = ctk.CTkButton(
            top_bar,
            text="📥 Import JSON",
            width=105,
            height=HEIGHT_BTN_SECONDARY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=FONT_BODY,
            command=self._import_snippets_json,
        )
        self.btn_snippet_import.pack(side="left", padx=GAP_XS, pady=GAP_SM)

        self.btn_snippet_export = ctk.CTkButton(
            top_bar,
            text="📤 Export JSON",
            width=105,
            height=HEIGHT_BTN_SECONDARY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=FONT_BODY,
            command=self._export_snippets_json,
        )
        self.btn_snippet_export.pack(side="left", padx=GAP_XS, pady=GAP_SM)

        self.snippet_search_entry = ctk.CTkEntry(
            top_bar,
            placeholder_text="🔍 Search snippets...",
            width=210,
            height=HEIGHT_INPUT,
            fg_color=COLOR_CARD_BG_ALT,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_INPUT,
        )
        self.snippet_search_entry.pack(side="right", padx=GAP_SM, pady=GAP_SM)
        self.snippet_search_entry.bind("<KeyRelease>", lambda e: self._refresh_snippets_list())

        # Category Filter Bar
        self.category_bar = ctk.CTkScrollableFrame(self.view_snippets, orientation="horizontal", height=36, fg_color="transparent")
        self.category_bar.grid(row=1, column=0, sticky="ew", pady=(0, GAP_SM))
        self._selected_category = "All"

        # Scrollable Snippet Cards
        self.snippets_scroll = ctk.CTkScrollableFrame(
            self.view_snippets,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        self.snippets_scroll.grid(row=2, column=0, sticky="nsew")
        self.snippets_scroll.grid_columnconfigure(0, weight=1)

    def _build_stats_view(self):
        self.view_stats = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_stats.grid_columnconfigure((0, 1, 2), weight=1)
        self.view_stats.grid_rowconfigure((1, 2, 3), weight=1)

        # Header title
        title = ctk.CTkLabel(
            self.view_stats,
            text="Session & Lifetime Statistics",
            font=FONT_PAGE_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, GAP_MD))

        # KPI Cards (Responsive 2 or 3 columns)
        self.stat_cards = {}
        self.stat_card_frames = []
        metrics_def = [
            ("chars", "Characters Typed", "0", "Total keystrokes simulated"),
            ("words", "Words Processed", "0", "Standard 5-char words"),
            ("lines", "Lines Processed", "0", "Total text lines"),
            ("time", "Total Elapsed Time", "0s", "Active typing duration"),
            ("wpm", "Average Speed", "0 WPM", "Calculated throughput"),
            ("sessions", "Completed Sessions", "0", "Finished typing jobs"),
        ]

        for i, (k, label, default_val, desc) in enumerate(metrics_def):
            r = 1 + (i // 3)
            c = i % 3
            card = ctk.CTkFrame(
                self.view_stats,
                fg_color=COLOR_CARD_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=RADIUS_CARD,
            )
            card.grid(row=r, column=c, padx=GAP_SM, pady=GAP_SM, sticky="nsew")
            self.stat_card_frames.append(card)

            lbl_title = ctk.CTkLabel(card, text=label, font=FONT_CARD_TITLE, text_color=COLOR_TEXT_SECONDARY)
            lbl_title.pack(anchor="w", padx=GAP_LG, pady=(GAP_MD, GAP_XS))

            lbl_val = ctk.CTkLabel(card, text=default_val, font=("Segoe UI", 24, "bold"), text_color=COLOR_CYAN_ACCENT if k in ("chars", "wpm") else COLOR_TEXT_PRIMARY)
            lbl_val.pack(anchor="w", padx=GAP_LG)

            lbl_desc = ctk.CTkLabel(card, text=desc, font=FONT_BODY_MUTED, text_color=COLOR_TEXT_MUTED)
            lbl_desc.pack(anchor="w", padx=GAP_LG, pady=(GAP_XS, GAP_MD))

            self.stat_cards[k] = lbl_val

        # Reset Stats Button
        self.btn_reset_stats = ctk.CTkButton(
            self.view_stats,
            text="🔄 Reset All Statistics",
            fg_color=COLOR_DANGER_BG,
            border_width=1,
            border_color=COLOR_DANGER_BORDER,
            hover_color=COLOR_DANGER_BORDER,
            text_color=COLOR_DANGER,
            corner_radius=RADIUS_BTN_SECONDARY,
            width=175,
            height=HEIGHT_BTN_SECONDARY,
            font=FONT_LABEL_BOLD,
            command=self._reset_stats,
        )
        self.btn_reset_stats.grid(row=4, column=0, sticky="w", padx=GAP_SM, pady=GAP_LG)

    def _build_shortcuts_view(self):
        self.view_shortcuts = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_shortcuts.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self.view_shortcuts,
            text="Global Keyboard Shortcuts",
            font=FONT_PAGE_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.pack(anchor="w", pady=(0, GAP_XS))

        info = ctk.CTkLabel(
            self.view_shortcuts,
            text="Global shortcuts work system-wide even when mines.root02 is minimized or unfocused.\n"
                 "Ensure hotkeys do not conflict with reserved Windows system shortcuts.",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TEXT_SECONDARY,
            justify="left",
        )
        info.pack(anchor="w", pady=(0, GAP_MD))

        table_frame = ctk.CTkFrame(
            self.view_shortcuts,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        table_frame.pack(fill="x")
        table_frame.grid_columnconfigure(1, weight=1)

        shortcuts = [
            ("Start Typing", "F6", "Triggers countdown and begins typing active text into focused window."),
            ("Pause / Resume", "F7", "Temporarily pauses keystrokes without losing character progress."),
            ("Stop Typing", "Escape", "Halts typing and resets the engine to IDLE."),
            ("Emergency Stop", "Ctrl+Shift+Escape", "Immediately cuts all typing threads and releases simulated modifier keys."),
        ]

        for idx, (action, key, desc) in enumerate(shortcuts):
            act_lbl = ctk.CTkLabel(table_frame, text=action, font=FONT_SECTION_HEADER, text_color=COLOR_TEXT_PRIMARY)
            act_lbl.grid(row=idx, column=0, padx=GAP_LG, pady=GAP_MD, sticky="w")

            key_pill = ctk.CTkLabel(
                table_frame,
                text=key,
                font=FONT_MONO_TOKEN,
                fg_color=COLOR_BTN_SECONDARY_BG,
                text_color=COLOR_CYAN_ACCENT,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=RADIUS_BADGE,
                padx=GAP_MD,
                pady=GAP_XS,
            )
            key_pill.grid(row=idx, column=1, padx=GAP_MD, pady=GAP_MD, sticky="w")

            desc_lbl = ctk.CTkLabel(table_frame, text=desc, font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY, justify="left", wraplength=280)
            desc_lbl.grid(row=idx, column=2, padx=GAP_LG, pady=GAP_MD, sticky="w")

    def _build_settings_view(self):
        self.view_settings = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_settings.grid_columnconfigure((0, 1), weight=1)
        self.view_settings.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(
            self.view_settings,
            text="Application Settings & Speed Tuning",
            font=FONT_PAGE_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, GAP_MD))

        settings_box = ctk.CTkScrollableFrame(
            self.view_settings,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        settings_box.grid(row=1, column=0, columnspan=2, sticky="nsew")
        settings_box.grid_columnconfigure(1, weight=1)

        s = self.settings_mgr.settings

        # -----------------------------------------------------------------
        # Section 1: General & Appearance
        # -----------------------------------------------------------------
        sec1_header = ctk.CTkLabel(
            settings_box,
            text="GENERAL & APPEARANCE",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec1_header.grid(row=0, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        # Theme
        ctk.CTkLabel(settings_box, text="Interface Theme:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=1, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        self.theme_opt = ctk.CTkOptionMenu(
            settings_box,
            values=["dark", "light", "system"],
            height=HEIGHT_INPUT,
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color=COLOR_NAV_HOVER_BG,
            corner_radius=RADIUS_INPUT,
            command=self._on_theme_changed,
        )
        self.theme_opt.set(s.theme)
        self.theme_opt.grid(row=1, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # Sound toggle
        ctk.CTkLabel(settings_box, text="Audio Cues (Completion/Stop):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=2, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        self.sound_switch = ctk.CTkSwitch(settings_box, text="Enabled", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if s.sound_notifications:
            self.sound_switch.select()
        else:
            self.sound_switch.deselect()
        self.sound_switch.grid(row=2, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # Floating HUD Overlay toggle
        ctk.CTkLabel(settings_box, text="Floating HUD Overlay:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=3, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        self.hud_switch = ctk.CTkSwitch(settings_box, text="Show on-top progress HUD during typing", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if getattr(s, "show_floating_hud", True):
            self.hud_switch.select()
        else:
            self.hud_switch.deselect()
        self.hud_switch.grid(row=3, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # Minimize to Tray & Start Minimized
        ctk.CTkLabel(settings_box, text="System Tray & Startup:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=4, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        startup_frame = ctk.CTkFrame(settings_box, fg_color="transparent")
        startup_frame.grid(row=4, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")
        self.min_switch = ctk.CTkSwitch(startup_frame, text="Start Minimized", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if s.start_minimized:
            self.min_switch.select()
        else:
            self.min_switch.deselect()
        self.min_switch.pack(side="left", padx=(0, GAP_LG))

        self.tray_switch = ctk.CTkSwitch(startup_frame, text="Minimize to Tray", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if getattr(s, "minimize_to_tray", False):
            self.tray_switch.select()
        else:
            self.tray_switch.deselect()
        self.tray_switch.pack(side="left")

        # Auto-save
        ctk.CTkLabel(settings_box, text="Auto-Save Preferences:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=5, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        self.autosave_switch = ctk.CTkSwitch(settings_box, text="Persist immediately on change", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if s.auto_save:
            self.autosave_switch.select()
        else:
            self.autosave_switch.deselect()
        self.autosave_switch.grid(row=5, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # -----------------------------------------------------------------
        # Section 2: Speed Presets
        # -----------------------------------------------------------------
        sec2_header = ctk.CTkLabel(
            settings_box,
            text="SPEED PRESETS (QUICK TUNING)",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec2_header.grid(row=6, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        preset_row = ctk.CTkFrame(settings_box, fg_color="transparent")
        preset_row.grid(row=7, column=0, columnspan=2, padx=GAP_LG, pady=GAP_SM, sticky="ew")

        preset_names = ["Normal", "Slow Human", "Fast"]
        if hasattr(s, "custom_speed_presets") and s.custom_speed_presets:
            preset_names.extend(list(s.custom_speed_presets.keys()))

        self.preset_opt = ctk.CTkOptionMenu(
            preset_row,
            values=preset_names,
            width=160,
            height=HEIGHT_INPUT,
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            corner_radius=RADIUS_INPUT,
            command=self._on_preset_selected,
        )
        self.preset_opt.set(getattr(s, "active_speed_preset", "Normal"))
        self.preset_opt.pack(side="left", padx=(0, GAP_MD))

        btn_save_preset = ctk.CTkButton(
            preset_row,
            text="💾 Save Current as Custom Preset",
            font=FONT_BODY,
            width=210,
            height=HEIGHT_BTN_TOOLBAR,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            corner_radius=RADIUS_BTN_TOOLBAR,
            command=self._save_custom_preset_dialog,
        )
        btn_save_preset.pack(side="left")

        # -----------------------------------------------------------------
        # Section 3: Human-Paced Mode Tuning
        # -----------------------------------------------------------------
        sec3_header = ctk.CTkLabel(
            settings_box,
            text="HUMAN-PACED MODE TUNING",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec3_header.grid(row=8, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        # WPM
        ctk.CTkLabel(settings_box, text="Typing Speed (WPM):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=9, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        wpm_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        wpm_box.grid(row=9, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        wpm_box.grid_columnconfigure(0, weight=1)

        init_wpm = getattr(s, "human_wpm", getattr(s, "default_wpm", 65))
        self.wpm_slider = ctk.CTkSlider(
            wpm_box,
            from_=10,
            to=300,
            number_of_steps=290,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_wpm_val.configure(text=f"{int(v)} WPM"),
        )
        self.wpm_slider.set(init_wpm)
        self.wpm_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        self.lbl_wpm_val = ctk.CTkLabel(wpm_box, text=f"{init_wpm} WPM", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_wpm_val.grid(row=0, column=1, sticky="e")

        # Variance
        ctk.CTkLabel(settings_box, text="Human Variance (%):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=10, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        var_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        var_box.grid(row=10, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        var_box.grid_columnconfigure(0, weight=1)

        init_var = getattr(s, "human_variance_percent", 15)
        self.variance_slider = ctk.CTkSlider(
            var_box,
            from_=0,
            to=50,
            number_of_steps=50,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_var_val.configure(text=f"{int(v)}%"),
        )
        self.variance_slider.set(init_var)
        self.variance_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        self.lbl_var_val = ctk.CTkLabel(var_box, text=f"{init_var}%", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_var_val.grid(row=0, column=1, sticky="e")

        # Punctuation pause
        ctk.CTkLabel(settings_box, text="Punctuation Pause (ms):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=11, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        punct_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        punct_box.grid(row=11, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        punct_box.grid_columnconfigure(0, weight=1)

        init_punct = getattr(s, "punctuation_pause_ms", 150)
        self.punct_slider = ctk.CTkSlider(
            punct_box,
            from_=0,
            to=1000,
            number_of_steps=100,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_punct_val.configure(text=f"{int(v)} ms"),
        )
        self.punct_slider.set(init_punct)
        self.punct_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        self.lbl_punct_val = ctk.CTkLabel(punct_box, text=f"{init_punct} ms", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_punct_val.grid(row=0, column=1, sticky="e")

        # Paragraph pause
        ctk.CTkLabel(settings_box, text="Paragraph Pause (ms):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=12, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        para_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        para_box.grid(row=12, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        para_box.grid_columnconfigure(0, weight=1)

        init_para = getattr(s, "paragraph_pause_ms", 350)
        self.para_slider = ctk.CTkSlider(
            para_box,
            from_=0,
            to=2000,
            number_of_steps=100,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_para_val.configure(text=f"{int(v)} ms"),
        )
        self.para_slider.set(init_para)
        self.para_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        self.lbl_para_val = ctk.CTkLabel(para_box, text=f"{init_para} ms", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_para_val.grid(row=0, column=1, sticky="e")

        # Typo Simulation
        ctk.CTkLabel(settings_box, text="Typo Simulation & Error Rate:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=13, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        typo_frame = ctk.CTkFrame(settings_box, fg_color="transparent")
        typo_frame.grid(row=13, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        typo_frame.grid_columnconfigure(1, weight=1)

        self.typo_switch = ctk.CTkSwitch(typo_frame, text="Simulate typos", progress_color=COLOR_BTN_PRIMARY_BG, text_color=COLOR_TEXT_PRIMARY)
        if getattr(s, "typo_simulation_enabled", False):
            self.typo_switch.select()
        else:
            self.typo_switch.deselect()
        self.typo_switch.grid(row=0, column=0, padx=(0, GAP_LG), sticky="w")

        init_typo_rate = getattr(s, "typo_rate_percent", 2)
        self.typo_rate_slider = ctk.CTkSlider(
            typo_frame,
            from_=1,
            to=10,
            number_of_steps=9,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_typo_val.configure(text=f"{int(v)}% error"),
        )
        self.typo_rate_slider.set(init_typo_rate)
        self.typo_rate_slider.grid(row=0, column=1, sticky="ew", padx=(0, GAP_MD))

        self.lbl_typo_val = ctk.CTkLabel(typo_frame, text=f"{init_typo_rate}% error", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_typo_val.grid(row=0, column=2, sticky="e")

        # -----------------------------------------------------------------
        # Section 4: Fixed-Interval Mode Tuning
        # -----------------------------------------------------------------
        sec4_header = ctk.CTkLabel(
            settings_box,
            text="FIXED-INTERVAL MODE TUNING",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec4_header.grid(row=14, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        ctk.CTkLabel(settings_box, text="Delay per Character (ms):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=15, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        fixed_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        fixed_box.grid(row=15, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        fixed_box.grid_columnconfigure(0, weight=1)

        init_fixed = getattr(s, "fixed_delay_ms", 50)
        self.fixed_delay_slider = ctk.CTkSlider(
            fixed_box,
            from_=1,
            to=2000,
            number_of_steps=200,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=self._on_fixed_delay_slider_changed,
        )
        self.fixed_delay_slider.set(init_fixed)
        self.fixed_delay_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        calc_wpm = max(1, 12000 // max(1, init_fixed))
        calc_cps = max(1, 1000 // max(1, init_fixed))
        self.lbl_fixed_val = ctk.CTkLabel(fixed_box, text=f"{init_fixed} ms (≈{calc_wpm} WPM / {calc_cps} CPS)", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=180)
        self.lbl_fixed_val.grid(row=0, column=1, sticky="e")

        # -----------------------------------------------------------------
        # Section 5: Fast Sequential Mode Tuning
        # -----------------------------------------------------------------
        sec5_header = ctk.CTkLabel(
            settings_box,
            text="FAST SEQUENTIAL MODE TUNING",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec5_header.grid(row=16, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        ctk.CTkLabel(settings_box, text="Speed (Characters Per Sec):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=17, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        cps_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        cps_box.grid(row=17, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        cps_box.grid_columnconfigure(0, weight=1)

        init_cps = getattr(s, "fast_cps", 50)
        self.cps_slider = ctk.CTkSlider(
            cps_box,
            from_=10,
            to=200,
            number_of_steps=190,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_cps_val.configure(text=f"{int(v)} CPS"),
        )
        self.cps_slider.set(init_cps)
        self.cps_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))

        self.lbl_cps_val = ctk.CTkLabel(cps_box, text=f"{init_cps} CPS", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_cps_val.grid(row=0, column=1, sticky="e")

        # Quick CPS buttons row
        quick_cps_row = ctk.CTkFrame(settings_box, fg_color="transparent")
        quick_cps_row.grid(row=18, column=1, padx=GAP_LG, pady=(GAP_2XS, GAP_SM), sticky="w")
        for label_text, cps_val in [("Normal (20 CPS)", 20), ("Fast (50 CPS)", 50), ("Turbo (100 CPS)", 100)]:
            btn_q = ctk.CTkButton(
                quick_cps_row,
                text=label_text,
                font=FONT_BODY_MUTED,
                width=110,
                height=HEIGHT_BTN_TOOLBAR,
                fg_color=COLOR_BTN_SECONDARY_BG,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                corner_radius=RADIUS_BTN_TOOLBAR,
                command=lambda val=cps_val: self._set_fast_cps(val),
            )
            btn_q.pack(side="left", padx=(0, GAP_SM))

        # -----------------------------------------------------------------
        # Section 6: Macro Mode Tuning
        # -----------------------------------------------------------------
        sec6_header = ctk.CTkLabel(
            settings_box,
            text="MACRO MODE TUNING",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec6_header.grid(row=19, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        ctk.CTkLabel(settings_box, text="Macro Speed Multiplier:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=20, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        mult_str = f"{getattr(s, 'macro_speed_multiplier', 1.0)}x"
        self.macro_mult_opt = ctk.CTkOptionMenu(
            settings_box,
            values=["0.25x", "0.5x", "1.0x", "2.0x", "4.0x"],
            height=HEIGHT_INPUT,
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            corner_radius=RADIUS_INPUT,
            width=120,
        )
        self.macro_mult_opt.set(mult_str if mult_str in ["0.25x", "0.5x", "1.0x", "2.0x", "4.0x"] else "1.0x")
        self.macro_mult_opt.grid(row=20, column=1, padx=GAP_LG, pady=GAP_SM, sticky="w")

        # -----------------------------------------------------------------
        # Section 7: Exact Paste Mode Tuning
        # -----------------------------------------------------------------
        sec7_header = ctk.CTkLabel(
            settings_box,
            text="EXACT PASTE MODE TUNING",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec7_header.grid(row=21, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        ctk.CTkLabel(settings_box, text="Pre-Paste Delay (ms):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=22, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        paste_pre_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        paste_pre_box.grid(row=22, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        paste_pre_box.grid_columnconfigure(0, weight=1)

        init_pre = getattr(s, "paste_wait_before_ms", 50)
        self.paste_before_slider = ctk.CTkSlider(
            paste_pre_box,
            from_=10,
            to=500,
            number_of_steps=49,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_paste_before.configure(text=f"{int(v)} ms"),
        )
        self.paste_before_slider.set(init_pre)
        self.paste_before_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))
        self.lbl_paste_before = ctk.CTkLabel(paste_pre_box, text=f"{init_pre} ms", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_paste_before.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(settings_box, text="Clipboard Restore Delay (ms):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).grid(row=23, column=0, padx=GAP_LG, pady=GAP_SM, sticky="w")
        paste_post_box = ctk.CTkFrame(settings_box, fg_color="transparent")
        paste_post_box.grid(row=23, column=1, padx=GAP_LG, pady=GAP_SM, sticky="ew")
        paste_post_box.grid_columnconfigure(0, weight=1)

        init_post = getattr(s, "paste_wait_after_ms", 150)
        self.paste_after_slider = ctk.CTkSlider(
            paste_post_box,
            from_=20,
            to=1000,
            number_of_steps=98,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_CYAN_ACCENT,
            fg_color=COLOR_BORDER,
            command=lambda v: self.lbl_paste_after.configure(text=f"{int(v)} ms"),
        )
        self.paste_after_slider.set(init_post)
        self.paste_after_slider.grid(row=0, column=0, sticky="ew", padx=(0, GAP_MD))
        self.lbl_paste_after = ctk.CTkLabel(paste_post_box, text=f"{init_post} ms", font=FONT_LABEL_BOLD, text_color=COLOR_CYAN_ACCENT, width=70)
        self.lbl_paste_after.grid(row=0, column=1, sticky="e")

        # -----------------------------------------------------------------
        # Section 8: Global Hotkeys Reference
        # -----------------------------------------------------------------
        sec8_header = ctk.CTkLabel(
            settings_box,
            text="GLOBAL HOTKEYS CONFIGURATION",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        sec8_header.grid(row=24, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_LG, GAP_SM), sticky="w")

        hk_info = [
            ("Start Automation", getattr(s, "hotkey_start", "F6")),
            ("Pause / Resume", getattr(s, "hotkey_pause", "F7")),
            ("Stop Automation", getattr(s, "hotkey_stop", "Esc")),
            ("Emergency Cut-Off", getattr(s, "hotkey_emergency", "Ctrl+Shift+Esc")),
            ("Dynamic Speed Up (+5 WPM)", getattr(s, "hotkey_speed_up", "Ctrl+Up")),
            ("Dynamic Speed Down (-5 WPM)", getattr(s, "hotkey_speed_down", "Ctrl+Down")),
        ]

        hk_table = ctk.CTkFrame(settings_box, fg_color="transparent")
        hk_table.grid(row=25, column=0, columnspan=2, padx=GAP_LG, pady=(GAP_XS, GAP_LG), sticky="ew")
        for h_idx, (action, key_seq) in enumerate(hk_info):
            ctk.CTkLabel(hk_table, text=action, font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY, anchor="w", width=WIDTH_LABEL_COL + 40).grid(row=h_idx, column=0, pady=GAP_2XS, sticky="w")
            ctk.CTkLabel(hk_table, text=key_seq, font=FONT_MONO_TOKEN, text_color=COLOR_CYAN_ACCENT, fg_color="#07192C", corner_radius=RADIUS_BADGE, padx=GAP_SM, pady=GAP_2XS).grid(row=h_idx, column=1, pady=GAP_2XS, sticky="w")

        # Save Button
        btn_save = ctk.CTkButton(
            self.view_settings,
            text="💾 Save Preferences & Speed Tuning",
            width=260,
            height=HEIGHT_BTN_PRIMARY,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=("Segoe UI", 12, "bold"),
            command=self._save_settings_from_ui,
        )
        btn_save.grid(row=2, column=0, sticky="w", pady=GAP_MD)

    def _on_fixed_delay_slider_changed(self, val):
        ms = int(val)
        wpm = max(1, 12000 // max(1, ms))
        cps = max(1, 1000 // max(1, ms))
        if hasattr(self, "lbl_fixed_val"):
            self.lbl_fixed_val.configure(text=f"{ms} ms (≈{wpm} WPM / {cps} CPS)")

    def _set_fast_cps(self, cps: int):
        if hasattr(self, "cps_slider"):
            self.cps_slider.set(cps)
        if hasattr(self, "lbl_cps_val"):
            self.lbl_cps_val.configure(text=f"{cps} CPS")

    def _on_preset_selected(self, preset_name: str):
        preset = self.settings_mgr.get_preset(preset_name)
        if not preset:
            return
        if hasattr(self, "wpm_slider") and "human_wpm" in preset:
            self.wpm_slider.set(preset["human_wpm"])
            self.lbl_wpm_val.configure(text=f"{preset['human_wpm']} WPM")
        if hasattr(self, "variance_slider") and "human_variance_percent" in preset:
            self.variance_slider.set(preset["human_variance_percent"])
            self.lbl_var_val.configure(text=f"{preset['human_variance_percent']}%")
        if hasattr(self, "punct_slider") and "punctuation_pause_ms" in preset:
            self.punct_slider.set(preset["punctuation_pause_ms"])
            self.lbl_punct_val.configure(text=f"{preset['punctuation_pause_ms']} ms")
        if hasattr(self, "para_slider") and "paragraph_pause_ms" in preset:
            self.para_slider.set(preset["paragraph_pause_ms"])
            self.lbl_para_val.configure(text=f"{preset['paragraph_pause_ms']} ms")
        if hasattr(self, "cps_slider") and "fast_cps" in preset:
            self.cps_slider.set(preset["fast_cps"])
            self.lbl_cps_val.configure(text=f"{preset['fast_cps']} CPS")

    def _save_custom_preset_dialog(self):
        modal = ctk.CTkToplevel(self.root)
        modal.title("Save Custom Preset")
        modal.geometry("380x165")
        modal.resizable(False, False)
        modal.configure(fg_color=COLOR_APP_BG)
        modal.transient(self.root)
        modal.lift()
        modal.focus_set()

        ctk.CTkLabel(modal, text="Enter Preset Name:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=PAD_DIALOG, pady=(PAD_DIALOG, GAP_XS))
        entry = ctk.CTkEntry(modal, width=320, height=HEIGHT_INPUT, fg_color=COLOR_CARD_BG_ALT, border_color=COLOR_BORDER, corner_radius=RADIUS_INPUT)
        entry.pack(padx=PAD_DIALOG, pady=GAP_XS)
        entry.focus()

        def do_save():
            name = entry.get().strip()
            if not name:
                messagebox.showerror("Error", "Preset name cannot be empty.", parent=modal)
                return
            current_vals = {
                "human_wpm": int(self.wpm_slider.get()),
                "human_variance_percent": int(self.variance_slider.get()),
                "punctuation_pause_ms": int(self.punct_slider.get()),
                "paragraph_pause_ms": int(self.para_slider.get()),
                "fast_cps": int(self.cps_slider.get()),
            }
            self.settings_mgr.save_custom_preset(name, current_vals)
            modal.destroy()
            messagebox.showinfo("Preset Saved", f"Custom preset '{name}' saved successfully.")

        btn = ctk.CTkButton(
            modal,
            text="Save Preset",
            command=do_save,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            width=130,
            height=HEIGHT_BTN_SECONDARY,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=FONT_LABEL_BOLD,
        )
        btn.pack(pady=GAP_MD)

    def _build_logs_view(self):
        self.view_logs = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_logs.grid_columnconfigure(0, weight=1)
        self.view_logs.grid_rowconfigure(1, weight=1)

        # Header title and action buttons
        header = ctk.CTkFrame(self.view_logs, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, GAP_MD))
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text="Activity & Operational Log",
            font=FONT_PAGE_TITLE,
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.grid(row=0, column=0, sticky="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        btn_copy = ctk.CTkButton(
            actions,
            text="📋 Copy All",
            width=90,
            height=HEIGHT_BTN_TOOLBAR,
            font=FONT_BODY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            corner_radius=RADIUS_BTN_TOOLBAR,
            command=self._copy_activity_log,
        )
        btn_copy.pack(side="left", padx=GAP_XS)

        btn_export = ctk.CTkButton(
            actions,
            text="💾 Export (.txt)",
            width=100,
            height=HEIGHT_BTN_TOOLBAR,
            font=FONT_BODY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            corner_radius=RADIUS_BTN_TOOLBAR,
            command=self._export_activity_log,
        )
        btn_export.pack(side="left", padx=GAP_XS)

        btn_clear = ctk.CTkButton(
            actions,
            text="🗑️ Clear",
            width=70,
            height=HEIGHT_BTN_TOOLBAR,
            font=FONT_BODY,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            corner_radius=RADIUS_BTN_TOOLBAR,
            command=self._clear_activity_log,
        )
        btn_clear.pack(side="left", padx=GAP_XS)

        # Log content text box
        self.log_textbox = ctk.CTkTextbox(
            self.view_logs,
            font=FONT_MONO_COMPACT,
            fg_color="#060C18",
            text_color=COLOR_TEXT_PRIMARY,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
            wrap="word",
        )
        self.log_textbox.grid(row=1, column=0, sticky="nsew")
        self.log_activity("mines.root02 activity monitor initialized. Ready.")

    def log_activity(self, message: str):
        ts = time.strftime("%H:%M:%S")
        entry = f"[{ts}] {message}\n"
        if hasattr(self, "log_textbox") and self.log_textbox:
            try:
                self.log_textbox.insert("end", entry)
                self.log_textbox.see("end")
            except Exception:
                pass

    def _copy_activity_log(self):
        if hasattr(self, "log_textbox") and self.log_textbox:
            content = self.log_textbox.get("1.0", "end-1c")
            if content:
                self.engine._clipboard.set_text(content)
                messagebox.showinfo("Copied", "Activity log copied to clipboard.")

    def _export_activity_log(self):
        if hasattr(self, "log_textbox") and self.log_textbox:
            content = self.log_textbox.get("1.0", "end-1c")
            path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
            if path:
                try:
                    write_text_file(Path(path), content)
                    messagebox.showinfo("Exported", f"Activity log exported to {path}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to export log: {e}")

    def _clear_activity_log(self):
        if hasattr(self, "log_textbox") and self.log_textbox:
            self.log_textbox.delete("1.0", "end")
            self.log_activity("Activity log cleared.")

    def _on_about_mousewheel(self, event):
        """Safe mousewheel fallback for the About view."""
        if not self._is_alive or getattr(self, "_current_view", None) != "about":
            return
        try:
            delta = getattr(event, "delta", 0)
            if delta and hasattr(self, "about_scroll"):
                self.about_scroll._parent_canvas.yview("scroll", -int(delta / 6), "units")
                return "break"
        except Exception:
            pass

    def _bind_about_mousewheel(self, widget):
        """CustomTkinter handles mousewheel natively; no recursive binding required."""
        pass

    def _update_about_wraplength(self, target_width: Optional[int] = None):
        """No-op: About view utilizes responsive structured grids with zero geometry recalculation lag."""
        pass

    def _create_about_card(
        self,
        tag_text: str = "",
        title_text: str = "",
        border_color: str = COLOR_BORDER,
        bottom_pad: int = GAP_MD,
    ) -> ctk.CTkFrame:
        """Helper to create a standard styled card for the About & Security view."""
        card = ctk.CTkFrame(
            self.about_scroll,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=border_color,
            corner_radius=RADIUS_CARD,
        )
        card.pack(fill="x", expand=False, padx=GAP_XS, pady=(0, bottom_pad))
        card.grid_columnconfigure(0, weight=1)

        row = 0
        if tag_text:
            tag_lbl = ctk.CTkLabel(
                card,
                text=tag_text.upper(),
                font=FONT_MICRO,
                text_color=COLOR_TEXT_MUTED,
                anchor="w",
            )
            tag_lbl.grid(row=row, column=0, padx=GAP_LG, pady=(GAP_MD, GAP_2XS), sticky="w")
            row += 1

        if title_text:
            title_lbl = ctk.CTkLabel(
                card,
                text=title_text,
                font=FONT_SECTION_HEADER,
                text_color=COLOR_TEXT_PRIMARY,
                anchor="w",
            )
            title_lbl.grid(row=row, column=0, padx=GAP_LG, pady=(GAP_2XS if tag_text else GAP_MD, GAP_SM), sticky="w")
            row += 1

        card._next_row = row
        return card

    def _add_about_desc(self, card: ctk.CTkFrame, text: str, pady: Tuple[int, int] = (GAP_2XS, GAP_MD)) -> ctk.CTkLabel:
        """Helper to append a readable description label to an about card."""
        lbl = ctk.CTkLabel(
            card,
            text=text,
            font=FONT_BODY,
            text_color=COLOR_TEXT_SECONDARY,
            justify="left",
            anchor="w",
        )
        row = getattr(card, "_next_row", 0)
        lbl.grid(row=row, column=0, padx=GAP_LG, pady=pady, sticky="ew")
        card._next_row = row + 1
        return lbl

    def _build_about_view(self):
        self.view_about = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_about.grid_columnconfigure(0, weight=1)
        self.view_about.grid_rowconfigure(0, weight=1)

        # Full-height scrollable container ensuring zero clipping on any window height
        self.about_scroll = ctk.CTkScrollableFrame(
            self.view_about,
            fg_color="transparent",
            corner_radius=0,
        )
        self.about_scroll.grid(row=0, column=0, sticky="nsew", padx=GAP_2XS, pady=GAP_2XS)
        self.about_scroll.grid_columnconfigure(0, weight=1)

        self._about_wrapping_labels = []

        # ---------------------------------------------------------------------
        # 1. Hero Header Card
        # ---------------------------------------------------------------------
        header_card = ctk.CTkFrame(
            self.about_scroll,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        header_card.pack(fill="x", expand=False, padx=GAP_XS, pady=(0, GAP_MD))
        header_card.grid_columnconfigure(1, weight=1)

        # Logo on left
        logo_loaded = False
        png_path = get_asset_path("icon.png")
        if HAS_PIL and png_path.exists():
            try:
                pil_logo_about = Image.open(png_path)
                self.about_logo_img = ctk.CTkImage(light_image=pil_logo_about, dark_image=pil_logo_about, size=(64, 64))
                logo_container = ctk.CTkFrame(
                    header_card,
                    fg_color="#071224",
                    border_width=1,
                    border_color="#1E3250",
                    corner_radius=RADIUS_CARD,
                    width=76,
                    height=76,
                )
                logo_container.pack_propagate(False)
                logo_container.grid(row=0, column=0, padx=GAP_LG, pady=GAP_LG, sticky="w")
                about_logo_lbl = ctk.CTkLabel(logo_container, text="", image=self.about_logo_img)
                about_logo_lbl.pack(expand=True)
                logo_loaded = True
            except Exception as e:
                logger.debug("Could not render logo in about header: %s", e)

        if not logo_loaded:
            logo_container = ctk.CTkFrame(
                header_card,
                fg_color="#071E3D",
                border_width=1,
                border_color="#0284C7",
                corner_radius=RADIUS_CARD,
                width=76,
                height=76,
            )
            logo_container.pack_propagate(False)
            logo_container.grid(row=0, column=0, padx=GAP_LG, pady=GAP_LG, sticky="w")
            fallback_monogram = ctk.CTkLabel(
                logo_container,
                text="mr",
                font=("Segoe UI", 24, "bold"),
                text_color="#FFFFFF",
            )
            fallback_monogram.pack(expand=True)

        # Header Titles & Quick Badges
        titles_frame = ctk.CTkFrame(header_card, fg_color="transparent")
        titles_frame.grid(row=0, column=1, padx=(GAP_XS, GAP_LG), pady=GAP_LG, sticky="ew")
        titles_frame.grid_columnconfigure(0, weight=1)

        app_title = ctk.CTkLabel(
            titles_frame,
            text="mines.root02",
            font=FONT_HERO_TITLE,
            text_color="#FFFFFF",
            anchor="w",
        )
        app_title.pack(anchor="w")

        app_subtitle = ctk.CTkLabel(
            titles_frame,
            text="Auto Typer for Windows",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        app_subtitle.pack(anchor="w", pady=(GAP_2XS, GAP_SM))

        badges_frame = ctk.CTkFrame(titles_frame, fg_color="transparent")
        badges_frame.pack(anchor="w")

        badge_version = ctk.CTkLabel(
            badges_frame,
            text="v1.1.0 • Desktop Edition",
            font=FONT_BODY,
            text_color=COLOR_TEXT_SECONDARY,
            fg_color="#0C162A",
            border_width=1,
            border_color="#1E3A5F",
            corner_radius=RADIUS_CARD,
            padx=GAP_MD,
            pady=GAP_XS,
        )
        badge_version.pack(side="left", padx=(0, GAP_SM))

        badge_offline = ctk.CTkLabel(
            badges_frame,
            text="🔒 100% Offline & Private",
            font=FONT_LABEL_BOLD,
            text_color=COLOR_SUCCESS,
            fg_color=COLOR_SUCCESS_BG,
            border_width=1,
            border_color=COLOR_SUCCESS_BORDER,
            corner_radius=RADIUS_CARD,
            padx=GAP_MD,
            pady=GAP_XS,
        )
        badge_offline.pack(side="left", padx=(0, GAP_SM))

        badge_license = ctk.CTkLabel(
            badges_frame,
            text="⚖️ MIT License",
            font=FONT_BODY,
            text_color="#60A5FA",
            fg_color="#0D1E36",
            border_width=1,
            border_color="#1D4ED8",
            corner_radius=RADIUS_CARD,
            padx=GAP_MD,
            pady=GAP_XS,
        )
        badge_license.pack(side="left", padx=(0, GAP_SM))

        badge_priv = ctk.CTkLabel(
            badges_frame,
            text="🛡️ Standard Privileges (No UAC)",
            font=FONT_BODY,
            text_color=COLOR_CYAN_ACCENT,
            fg_color="#071E3D",
            border_width=1,
            border_color="#0284C7",
            corner_radius=RADIUS_CARD,
            padx=GAP_MD,
            pady=GAP_XS,
        )
        badge_priv.pack(side="left")

        # ---------------------------------------------------------------------
        # 2. Developer Details Card
        # ---------------------------------------------------------------------
        dev_card = ctk.CTkFrame(
            self.about_scroll,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        dev_card.pack(fill="x", expand=False, padx=GAP_XS, pady=(0, GAP_MD))
        dev_card.grid_columnconfigure(0, weight=1)

        dev_tag = ctk.CTkLabel(
            dev_card,
            text="DEVELOPER",
            font=FONT_MICRO,
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        dev_tag.pack(anchor="w", padx=GAP_LG, pady=(GAP_MD, GAP_XS))

        dev_row = ctk.CTkFrame(dev_card, fg_color="transparent")
        dev_row.pack(fill="x", padx=GAP_LG, pady=(0, GAP_MD))

        lbl_dev_label = ctk.CTkLabel(
            dev_row,
            text="Developer:",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        lbl_dev_label.pack(side="left", padx=(0, GAP_MD))

        lbl_dev_val = ctk.CTkLabel(
            dev_row,
            text="MInesh_Rathva",
            font=("Segoe UI", 16, "bold"),
            text_color=COLOR_CYAN_ACCENT,
            anchor="w",
        )
        lbl_dev_val.pack(side="left")

        # ---------------------------------------------------------------------
        # 3. Software Specifications Card
        # ---------------------------------------------------------------------
        specs_card = ctk.CTkFrame(
            self.about_scroll,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        specs_card.pack(fill="x", expand=False, padx=GAP_XS, pady=(0, GAP_MD))
        specs_card.grid_columnconfigure(0, weight=1)

        specs_tag = ctk.CTkLabel(
            specs_card,
            text="SOFTWARE SPECIFICATIONS",
            font=FONT_MICRO,
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        specs_tag.pack(anchor="w", padx=GAP_LG, pady=(GAP_MD, GAP_XS))

        specs_title = ctk.CTkLabel(
            specs_card,
            text="📦 Technical Specifications & Details",
            font=FONT_SECTION_HEADER,
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w",
        )
        specs_title.pack(anchor="w", padx=GAP_LG, pady=(0, GAP_SM))

        specs_table = ctk.CTkFrame(specs_card, fg_color="transparent")
        specs_table.pack(fill="x", padx=GAP_LG, pady=(0, GAP_MD))
        specs_table.grid_columnconfigure(1, weight=1)

        app_specs = [
            ("Application Name", "mines.root02"),
            ("Developer", "MInesh_Rathva"),
            ("Version", "1.1.0 (Desktop Edition)"),
            ("Operating System", "Windows 10 / Windows 11 (64-bit)"),
            ("Application Type", "Desktop Auto Typer & Keystroke Automation"),
            ("High-DPI Awareness", "Per-Monitor V2 Crisp Scaling (100%–400%)"),
            ("Execution Privilege", "Standard User Account (Zero Admin / UAC Required)"),
            ("Network & Telemetry", "100% Offline (Zero Network, Zero Cloud, Zero Tracking)"),
            ("Multilingual Engine", "Native Win32 SendInput (16-bit Gujarati, Indic & UTF-16 Verified)"),
            ("Automation Modes", "5 Modes (Human-Paced, Fixed-Interval, Fast, Macro, Exact Paste)"),
            ("Timer Resolution", "Windows Multimedia Timer (1ms High-Precision)"),
            ("Dynamic Speed Tuning", "Ctrl+Up (+5 WPM) • Ctrl+Down (-5 WPM) Live Keystroke Adjust"),
            ("Emergency Stop", "Ctrl+Shift+Esc (Instant Abort & Modifier Release)"),
            ("Control Hotkeys", "F6 Start • F7 Pause/Resume • Esc Stop"),
            ("Overlay Mode", "Floating Draggable HUD with Live Progress & Controls"),
            ("Local Storage", "Strictly Local Files Only (settings.json, snippets.json)"),
            ("Software License", "MIT License (Free & Open Source)"),
        ]

        for idx, (prop_name, prop_val) in enumerate(app_specs):
            p_lbl = ctk.CTkLabel(
                specs_table,
                text=prop_name,
                font=FONT_BODY,
                text_color=COLOR_TEXT_MUTED,
                anchor="w",
                width=WIDTH_LABEL_COL + 5,
            )
            p_lbl.grid(row=idx, column=0, padx=(0, GAP_MD), pady=GAP_XS, sticky="w")

            v_lbl = ctk.CTkLabel(
                specs_table,
                text=prop_val,
                font=FONT_BODY,
                text_color=COLOR_CYAN_ACCENT if prop_name in ("Developer", "Software License", "Network & Telemetry", "Multilingual Engine", "Timer Resolution") else COLOR_TEXT_PRIMARY,
                anchor="w",
            )
            v_lbl.grid(row=idx, column=1, pady=GAP_XS, sticky="w")

        # ---------------------------------------------------------------------
        # 4. Legal & Copyright Card
        # ---------------------------------------------------------------------
        copy_card = ctk.CTkFrame(
            self.about_scroll,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
        )
        copy_card.pack(fill="x", expand=False, padx=GAP_XS, pady=(0, GAP_XL))
        copy_card.grid_columnconfigure(0, weight=1)

        lbl_copy = ctk.CTkLabel(
            copy_card,
            text="Copyright © 2026 MInesh_Rathva. All rights reserved under the MIT License.",
            font=FONT_LABEL_BOLD,
            text_color="#FFFFFF",
            anchor="w",
        )
        lbl_copy.pack(anchor="w", padx=GAP_LG, pady=(GAP_MD, GAP_2XS))

        self.lbl_about = ctk.CTkLabel(
            copy_card,
            text="Created and independently developed by MInesh_Rathva for secure, high-precision desktop keystroke automation.",
            font=FONT_BODY_MUTED,
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        self.lbl_about.pack(anchor="w", padx=GAP_LG, pady=(0, GAP_MD))

    # =========================================================================
    # Navigation & View Switching
    # =========================================================================

    def _switch_view(self, view_name: str):
        self._current_view = view_name
        views = {
            "editor": self.view_editor,
            "snippets": self.view_snippets,
            "stats": self.view_stats,
            "shortcuts": self.view_shortcuts,
            "settings": self.view_settings,
            "logs": self.view_logs,
            "about": self.view_about,
        }

        for k, f in views.items():
            if k == view_name:
                f.grid(row=0, column=0, sticky="nsew")
            else:
                f.grid_forget()

        # Update sidebar button states: active gets glowing cyan/blue pill
        for k, btn in self.nav_buttons.items():
            if k == view_name:
                btn.configure(
                    fg_color=COLOR_NAV_SELECTED_BG,
                    hover_color=COLOR_BTN_PRIMARY_HOVER,
                    text_color=COLOR_NAV_SELECTED_TEXT,
                    font=("Segoe UI", 12, "bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    hover_color=COLOR_NAV_HOVER_BG,
                    text_color=COLOR_TEXT_SECONDARY,
                    font=("Segoe UI", 12, "normal"),
                )

        if view_name == "snippets":
            self._refresh_snippets_list()
        elif view_name == "stats":
            self._refresh_stats_display()
        elif view_name == "about":
            try:
                self.about_scroll._parent_canvas.yview_moveto(0.0)
                self.about_scroll._parent_canvas.xview_moveto(0.0)
            except Exception:
                pass
        elif view_name == "logs":
            try:
                self.log_textbox.see("end")
            except Exception:
                pass

    # =========================================================================
    # Editor & Typing Actions
    # =========================================================================

    def _on_text_modified(self, event=None):
        content = self.text_editor.get("1.0", "end-1c")
        metrics = calculate_metrics(content)
        self.label_char_count.configure(text=f"Characters: {metrics.characters}")
        self.label_word_count.configure(text=f"Words: {metrics.words}")
        self.label_line_count.configure(text=f"Lines: {metrics.lines}")

        # If a typing operation is actively running, do not interrupt it or change session state
        if self.engine.is_running():
            return

        # If previous session finished, errored, or stopped, reset UI session state
        if self.engine.state in (TypingState.COMPLETED, TypingState.ERROR, TypingState.STOPPING):
            self.engine.reset()
            self.status_pill.configure(
                text="● IDLE",
                text_color=COLOR_SUCCESS,
                fg_color=COLOR_SUCCESS_BG,
                border_color=COLOR_SUCCESS_BORDER,
            )
            self.progress_bar.set(0)
            self.progress_status_label.configure(text="Ready. Enter or paste text, select mode, and press Start.")
            self.progress_counter_label.configure(text="0 / 0 chars (0%)")
            self.btn_pause.configure(
                state="disabled",
                text="⏸ Pause (F7)",
                fg_color=COLOR_DISABLED_BG,
                text_color=COLOR_DISABLED_TEXT,
            )
            self.btn_stop.configure(
                state="disabled",
                fg_color=COLOR_DISABLED_BG,
                text_color=COLOR_DISABLED_TEXT,
            )

        # Start button state based on presence of valid text
        has_valid_text = bool(content and content.strip())
        if has_valid_text:
            self.btn_start.configure(
                state="normal",
                fg_color=COLOR_BTN_PRIMARY_BG,
                hover_color=COLOR_BTN_PRIMARY_HOVER,
                text_color=COLOR_BTN_PRIMARY_TEXT,
            )
        else:
            self.btn_start.configure(
                state="disabled",
                fg_color=COLOR_DISABLED_BG,
                text_color=COLOR_DISABLED_TEXT,
            )

    def _paste_clipboard(self):
        text = self.engine._clipboard.get_text()
        if text:
            self.text_editor.insert("insert", text)
            self._on_text_modified()

    def _clear_editor(self):
        self.text_editor.delete("1.0", "end")
        self._on_text_modified()

    def _import_txt(self):
        path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if path:
            try:
                content = read_text_file(Path(path))
                self.text_editor.delete("1.0", "end")
                self.text_editor.insert("1.0", content)
                self._on_text_modified()
            except Exception as e:
                messagebox.showerror("Import Error", f"Failed to import file:\n{e}")

    def _export_txt(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if path:
            try:
                content = self.text_editor.get("1.0", "end-1c")
                write_text_file(Path(path), content)
                messagebox.showinfo("Export Successful", f"Saved {len(content)} characters to {path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export file:\n{e}")

    def _insert_macro_token(self, token: str):
        self.text_editor.insert("insert", token)
        self._on_text_modified()

    def _show_macro_preview(self):
        content = self.text_editor.get("1.0", "end-1c")
        previews = generate_macro_preview(content)
        preview_text = "\n".join(previews)

        win = ctk.CTkToplevel(self.root)
        win.title("Interpreted Macro Execution Plan — mines.root02")
        win.geometry("560x440")
        win.minsize(380, 280)
        win.configure(fg_color=COLOR_APP_BG)
        win.transient(self.root)
        win.lift()

        box = ctk.CTkTextbox(
            win,
            font=FONT_MONO_BODY,
            fg_color="#090E1A",
            text_color=COLOR_TEXT_PRIMARY,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=RADIUS_CARD,
            wrap="word",
        )
        box.pack(fill="both", expand=True, padx=PAD_DIALOG, pady=PAD_DIALOG)
        box.insert("1.0", preview_text)
        box.configure(state="disabled")

    def _on_mode_selected(self, choice: str):
        self.footer_mode.configure(text=f"Mode: {choice}")

    def _start_typing(self):
        content = self.text_editor.get("1.0", "end-1c")
        if not content or not content.strip():
            return

        mode_str = self.mode_selector.get().lower().replace(" ", "").replace("-", "")
        mode_map = {
            "humanpacedmode": TypingMode.HUMAN_PACED,
            "human": TypingMode.HUMAN_PACED,
            "exactpastemode": TypingMode.EXACT_PASTE,
            "paste": TypingMode.EXACT_PASTE,
            "fixedintervalmode": TypingMode.FIXED_INTERVAL,
            "fixed": TypingMode.FIXED_INTERVAL,
            "fastmode": TypingMode.FAST,
            "fast": TypingMode.FAST,
            "macromode": TypingMode.MACRO,
            "macro": TypingMode.MACRO,
        }
        mode = mode_map.get(mode_str, TypingMode.EXACT_PASTE)

        cd_str = self.countdown_selector.get()
        cd_secs = int(cd_str.split()[0])

        # Validate
        res = validate_typing_request(content, mode.value, cd_secs)
        if not res.is_valid:
            messagebox.showerror("Cannot Start", res.error_message)
            return

        if res.warnings:
            warn_msg = "\n".join(res.warnings)
            if not messagebox.askyesno("Notice", f"{warn_msg}\n\nDo you want to continue?"):
                return

        # Check repeat count
        repeat_cnt = 1
        if hasattr(self, "repeat_selector") and self.repeat_selector:
            try:
                repeat_cnt = int(self.repeat_selector.get().split("x")[0])
            except Exception:
                repeat_cnt = 1

        import os
        s = self.settings_mgr.settings
        cfg = EngineConfig(
            mode=mode,
            wpm=int(self.wpm_slider.get() if hasattr(self, "wpm_slider") else getattr(s, "human_wpm", 65)),
            variance_percent=int(self.variance_slider.get() if hasattr(self, "variance_slider") else getattr(s, "human_variance_percent", 15)),
            punctuation_pause_ms=int(self.punct_slider.get() if hasattr(self, "punct_slider") else getattr(s, "punctuation_pause_ms", 150)),
            paragraph_pause_ms=int(self.para_slider.get() if hasattr(self, "para_slider") else getattr(s, "paragraph_pause_ms", 350)),
            typo_simulation_enabled=bool(self.typo_switch.get() if hasattr(self, "typo_switch") else getattr(s, "typo_simulation_enabled", False)),
            typo_rate_percent=int(self.typo_rate_slider.get() if hasattr(self, "typo_rate_slider") else getattr(s, "typo_rate_percent", 2)),
            fixed_delay_ms=int(self.fixed_delay_slider.get() if hasattr(self, "fixed_delay_slider") else getattr(s, "fixed_delay_ms", 50)),
            fast_cps=int(self.cps_slider.get() if hasattr(self, "cps_slider") else getattr(s, "fast_cps", 50)),
            macro_speed_multiplier=float(self.macro_mult_opt.get().split("x")[0]) if hasattr(self, "macro_mult_opt") else getattr(s, "macro_speed_multiplier", 1.0),
            paste_wait_before_ms=int(self.paste_before_slider.get() if hasattr(self, "paste_before_slider") else getattr(s, "paste_wait_before_ms", 50)),
            paste_wait_after_ms=int(self.paste_after_slider.get() if hasattr(self, "paste_after_slider") else getattr(s, "paste_wait_after_ms", 150)),
            countdown_seconds=cd_secs,
            repeat_count=repeat_cnt,
            repeat_delay_sec=float(getattr(s, "repeat_delay_sec", 1.0)),
            wait_for_target_focus=(cd_secs > 0),
            app_pid=os.getpid(),
        )

        self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
        self.btn_pause.configure(
            state="normal" if cd_secs == 0 else "disabled",
            text="⏸ Pause (F7)",
            fg_color=COLOR_BTN_SECONDARY_BG if cd_secs == 0 else COLOR_DISABLED_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY if cd_secs == 0 else COLOR_DISABLED_TEXT,
        )
        self.btn_stop.configure(
            state="normal",
            fg_color=COLOR_DANGER,
            hover_color="#B91C1C",
            text_color="#FFFFFF",
        )

        # Reset progress bar and counter for new session
        self.progress_bar.set(0)
        self.progress_counter_label.configure(text=f"0 / {len(content)} chars (0%)")

        # Spawn Floating HUD overlay if enabled
        if getattr(s, "show_floating_hud", True) and HAS_CTK:
            try:
                if self._hud is None or not self._hud.winfo_exists():
                    self._hud = FloatingHUD(self.root, on_pause=self._toggle_pause, on_stop=self._stop_typing)
            except Exception as e:
                logger.debug("Could not initialize FloatingHUD: %s", e)

        self.log_activity(f"Starting automation: Mode={mode.value}, Length={len(content)} chars, Repeats={repeat_cnt}x")
        self.engine.start(content, cfg)

    def _toggle_pause(self):
        self.engine.toggle_pause()

    def _stop_typing(self):
        if self._hud and self._hud.winfo_exists():
            try:
                self._hud.destroy()
            except Exception:
                pass
            self._hud = None
        self.log_activity("Automation stopped by user.")
        self.engine.stop()
        self.engine.stop()

    # =========================================================================
    # Thread-Safe Callbacks
    # =========================================================================

    def _schedule_queue_processing(self):
        if not self._is_alive or not self.root:
            return
        self._process_ui_queue()
        try:
            self._after_id = self.root.after(20, self._schedule_queue_processing)
        except Exception:
            self._after_id = None

    def _process_ui_queue(self):
        while not self._ui_queue.empty():
            try:
                cb = self._ui_queue.get_nowait()
                cb()
            except queue.Empty:
                break
            except Exception as e:
                logger.error("Error executing queued UI callback: %s", e)

    def _thread_safe_state_change(self, state: TypingState, message: str):
        self._ui_queue.put(lambda: self._apply_state_change(state, message))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _apply_state_change(self, state: TypingState, message: str):
        colors = {
            TypingState.IDLE: (COLOR_SUCCESS, COLOR_SUCCESS_BG, COLOR_SUCCESS_BORDER),
            TypingState.COUNTDOWN: (COLOR_CYAN_ACCENT, COLOR_CYAN_STATUS_BG, COLOR_CYAN_STATUS_BORDER),
            TypingState.TYPING: (COLOR_CYAN_ACCENT, COLOR_CYAN_STATUS_BG, COLOR_CYAN_STATUS_BORDER),
            TypingState.PAUSED: (COLOR_WARNING, COLOR_WARNING_BG, COLOR_WARNING_BORDER),
            TypingState.STOPPING: (COLOR_DANGER, COLOR_DANGER_BG, COLOR_DANGER_BORDER),
            TypingState.COMPLETED: (COLOR_SUCCESS, COLOR_SUCCESS_BG, COLOR_SUCCESS_BORDER),
            TypingState.ERROR: (COLOR_DANGER, COLOR_DANGER_BG, COLOR_DANGER_BORDER),
        }

        fg, bg, border = colors.get(state, (COLOR_SUCCESS, COLOR_SUCCESS_BG, COLOR_SUCCESS_BORDER))
        self.status_pill.configure(text=f"● {state.value}", text_color=fg, fg_color=bg, border_color=border)

        if message:
            self.progress_status_label.configure(text=message)

        content = self.text_editor.get("1.0", "end-1c")
        has_valid_text = bool(content and content.strip())

        if state == TypingState.COUNTDOWN:
            self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(state="disabled", text="⏸ Pause (F7)", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_stop.configure(state="normal", fg_color=COLOR_DANGER, hover_color="#B91C1C", text_color="#FFFFFF")
        elif state == TypingState.TYPING:
            self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(
                state="normal",
                text="⏸ Pause (F7)",
                fg_color=COLOR_BTN_SECONDARY_BG,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                text_color=COLOR_BTN_SECONDARY_TEXT,
            )
            self.btn_stop.configure(state="normal", fg_color=COLOR_DANGER, hover_color="#B91C1C", text_color="#FFFFFF")
        elif state == TypingState.PAUSED:
            self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(
                state="normal",
                text="▶ Resume (F7)",
                fg_color=COLOR_WARNING,
                hover_color="#D97706",
                text_color="#FFFFFF",
            )
            self.btn_stop.configure(state="normal", fg_color=COLOR_DANGER, hover_color="#B91C1C", text_color="#FFFFFF")
        elif state == TypingState.STOPPING:
            self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(state="disabled", text="⏸ Pause (F7)", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_stop.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
        elif state in (TypingState.IDLE, TypingState.COMPLETED, TypingState.ERROR):
            if has_valid_text:
                self.btn_start.configure(
                    state="normal",
                    fg_color=COLOR_BTN_PRIMARY_BG,
                    hover_color=COLOR_BTN_PRIMARY_HOVER,
                    text_color=COLOR_BTN_PRIMARY_TEXT,
                )
            else:
                self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(
                state="disabled",
                text="⏸ Pause (F7)",
                fg_color=COLOR_DISABLED_BG,
                text_color=COLOR_DISABLED_TEXT,
            )
            self.btn_stop.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)

    def _thread_safe_progress(self, current: int, total: int, elapsed: float, est_rem: float = 0.0):
        self._ui_queue.put(lambda: self._apply_progress(current, total, elapsed, est_rem))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _apply_progress(self, current: int, total: int, elapsed: float, est_rem: float = 0.0):
        frac = current / max(1, total)
        self.progress_bar.set(frac)
        pct = int(frac * 100)
        rem_text = f" • Est. Rem: {est_rem:.1f}s" if est_rem > 0 else ""
        self.progress_counter_label.configure(text=f"{current} / {total} chars ({pct}%) • Elapsed: {elapsed:.1f}s{rem_text}")
        if self._hud and self._hud.winfo_exists():
            cfg = getattr(self.engine, "config", None)
            mode = getattr(cfg, "mode", None)
            speed_txt = f"{getattr(cfg, 'wpm', 65)} WPM" if mode == TypingMode.HUMAN_PACED else f"{getattr(cfg, 'fast_cps', 50)} CPS"
            self._hud.update_hud(current, total, speed_txt, est_rem, "TYPING")

    def _thread_safe_finished(self, chars: int, words: int = 0, lines: int = 0, elapsed: float = 0.0):
        self._ui_queue.put(lambda: self._apply_finished(chars, words, lines, elapsed))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _apply_finished(self, chars: int, words: int = 0, lines: int = 0, elapsed: float = 0.0):
        self.stats_mgr.record_session(chars, words, lines, elapsed)
        self._refresh_stats_display()
        if self._hud and self._hud.winfo_exists():
            try:
                self._hud.destroy()
            except Exception:
                pass
            self._hud = None
        self.log_activity(f"Automation finished: {chars} chars ({words} words) in {elapsed:.1f}s.")

    # =========================================================================
    # Snippets Logic
    # =========================================================================

    def _refresh_snippets_list(self):
        for widget in self.snippets_scroll.winfo_children():
            widget.destroy()

        query = self.snippet_search_entry.get()
        snippets = self.snippet_mgr.search(query, self._selected_category)

        # Refresh category buttons
        for w in self.category_bar.winfo_children():
            w.destroy()

        for cat in self.snippet_mgr.get_categories():
            is_active = (cat == self._selected_category)
            btn = ctk.CTkButton(
                self.category_bar,
                text=cat,
                height=HEIGHT_BTN_TOOLBAR,
                fg_color=COLOR_NAV_SELECTED_BG if is_active else COLOR_CARD_BG,
                hover_color=COLOR_NAV_HOVER_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                text_color=COLOR_CYAN_ACCENT if is_active else COLOR_TEXT_SECONDARY,
                corner_radius=RADIUS_BTN_TOOLBAR,
                font=("Segoe UI", 10, "bold" if is_active else "normal"),
                command=lambda c=cat: self._set_snippet_category(c),
            )
            btn.pack(side="left", padx=GAP_XS)

        if not snippets:
            empty_lbl = ctk.CTkLabel(
                self.snippets_scroll,
                text="No snippets match your search.",
                text_color=COLOR_TEXT_MUTED,
                font=FONT_CARD_TITLE,
            )
            empty_lbl.pack(pady=30)
            return

        for s in snippets:
            card = ctk.CTkFrame(
                self.snippets_scroll,
                fg_color=COLOR_CARD_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=RADIUS_CARD,
            )
            card.pack(fill="x", padx=GAP_SM, pady=GAP_XS)
            card.grid_columnconfigure(1, weight=1)

            # Left meta
            lbl_name = ctk.CTkLabel(
                card,
                text=s.name,
                font=FONT_SECTION_HEADER,
                text_color=COLOR_TEXT_PRIMARY,
                anchor="w",
            )
            lbl_name.grid(row=0, column=0, padx=GAP_MD, pady=(GAP_SM, GAP_2XS), sticky="w")

            cat_badge = ctk.CTkLabel(
                card,
                text=s.category,
                font=FONT_MICRO,
                fg_color=COLOR_APP_BG,
                text_color=COLOR_CYAN_ACCENT,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=RADIUS_BADGE,
                padx=GAP_SM,
                pady=GAP_2XS,
            )
            cat_badge.grid(row=0, column=1, padx=GAP_SM, pady=(GAP_SM, GAP_2XS), sticky="w")

            preview_text = s.content.replace("\n", " ")[:65]
            if len(s.content) > 65:
                preview_text += "..."
            lbl_snippet = ctk.CTkLabel(
                card,
                text=preview_text,
                font=FONT_MONO_COMPACT,
                text_color=COLOR_TEXT_SECONDARY,
                anchor="w",
            )
            lbl_snippet.grid(row=1, column=0, columnspan=2, padx=GAP_MD, pady=(0, GAP_SM), sticky="w")

            # Actions
            btn_box = ctk.CTkFrame(card, fg_color="transparent")
            btn_box.grid(row=0, column=2, rowspan=2, padx=GAP_MD, pady=GAP_SM, sticky="e")

            btn_load = ctk.CTkButton(
                btn_box,
                text="Load to Editor",
                width=100,
                height=HEIGHT_BTN_TOOLBAR,
                fg_color=COLOR_BTN_PRIMARY_BG,
                hover_color=COLOR_BTN_PRIMARY_HOVER,
                text_color=COLOR_BTN_PRIMARY_TEXT,
                corner_radius=RADIUS_BTN_TOOLBAR,
                font=("Segoe UI", 11, "bold"),
                command=lambda snip=s: self._load_snippet(snip),
            )
            btn_load.pack(side="left", padx=GAP_XS)

            btn_dup = ctk.CTkButton(
                btn_box,
                text="Duplicate",
                width=75,
                height=HEIGHT_BTN_TOOLBAR,
                fg_color=COLOR_BTN_SECONDARY_BG,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                text_color=COLOR_TEXT_PRIMARY,
                corner_radius=RADIUS_BTN_TOOLBAR,
                font=FONT_BODY,
                command=lambda sid=s.id: self._duplicate_snippet(sid),
            )
            btn_dup.pack(side="left", padx=GAP_XS)

            btn_del = ctk.CTkButton(
                btn_box,
                text="Delete",
                width=65,
                height=HEIGHT_BTN_TOOLBAR,
                fg_color=COLOR_DANGER_BG,
                border_width=1,
                border_color=COLOR_DANGER_BORDER,
                hover_color=COLOR_DANGER_BORDER,
                text_color=COLOR_DANGER,
                corner_radius=RADIUS_BTN_TOOLBAR,
                font=FONT_BODY,
                command=lambda sid=s.id: self._delete_snippet(sid),
            )
            btn_del.pack(side="left", padx=GAP_XS)

    def _set_snippet_category(self, cat: str):
        self._selected_category = cat
        self._refresh_snippets_list()

    def _load_snippet(self, s: Snippet):
        self.text_editor.delete("1.0", "end")
        self.text_editor.insert("1.0", s.content)
        self._on_text_modified()

        # Switch mode to snippet's preferred mode and trigger mode update handler
        mode_names = {
            "human": "Human-Paced Mode",
            "fixed": "Fixed-Interval Mode",
            "fast": "Fast Mode",
            "paste": "Exact Paste Mode",
            "macro": "Macro Mode",
        }
        if s.typing_mode in mode_names:
            mapped_mode = mode_names[s.typing_mode]
            self.mode_selector.set(mapped_mode)
            self._on_mode_selected(mapped_mode)

        self._switch_view("editor")

    def _duplicate_snippet(self, sid: str):
        self.snippet_mgr.duplicate(sid)
        self._refresh_snippets_list()

    def _delete_snippet(self, sid: str):
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this snippet?"):
            self.snippet_mgr.delete(sid)
            self._refresh_snippets_list()

    def _open_new_snippet_modal(self):
        modal = ctk.CTkToplevel(self.root)
        modal.title("Create New Snippet — mines.root02")
        modal.geometry("540x480")
        modal.minsize(420, 380)
        modal.configure(fg_color=COLOR_APP_BG)
        modal.transient(self.root)
        modal.lift()
        modal.focus_set()
        try:
            modal.grab_set()
        except Exception:
            pass

        def on_modal_close():
            try:
                modal.grab_release()
            except Exception:
                pass
            modal.destroy()

        modal.protocol("WM_DELETE_WINDOW", on_modal_close)

        ctk.CTkLabel(modal, text="Snippet Name:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=PAD_DIALOG, pady=(PAD_DIALOG, GAP_2XS))
        entry_name = ctk.CTkEntry(
            modal,
            height=HEIGHT_INPUT,
            fg_color=COLOR_CARD_BG_ALT,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_INPUT,
        )
        entry_name.pack(padx=PAD_DIALOG, pady=GAP_2XS, fill="x")

        ctk.CTkLabel(modal, text="Category:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=PAD_DIALOG, pady=(GAP_MD, GAP_2XS))
        entry_cat = ctk.CTkEntry(
            modal,
            placeholder_text="e.g. Email, Automation, Code, Gujarati",
            height=HEIGHT_INPUT,
            fg_color=COLOR_CARD_BG_ALT,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_INPUT,
        )
        entry_cat.pack(padx=PAD_DIALOG, pady=GAP_2XS, fill="x")

        ctk.CTkLabel(modal, text="Trigger Hotkey (Optional):", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=PAD_DIALOG, pady=(GAP_MD, GAP_2XS))
        entry_hk = ctk.CTkEntry(
            modal,
            placeholder_text="e.g. <ctrl>+<alt>+1",
            height=HEIGHT_INPUT,
            fg_color=COLOR_CARD_BG_ALT,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_INPUT,
        )
        entry_hk.pack(padx=PAD_DIALOG, pady=GAP_2XS, fill="x")

        ctk.CTkLabel(modal, text="Snippet Content:", font=FONT_CARD_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=PAD_DIALOG, pady=(GAP_MD, GAP_2XS))
        text_content = ctk.CTkTextbox(
            modal,
            font=FONT_MONO_BODY,
            fg_color="#090E1A",
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=RADIUS_INPUT,
        )
        text_content.pack(padx=PAD_DIALOG, pady=GAP_2XS, fill="both", expand=True)

        def save():
            name = entry_name.get().strip()
            cat = entry_cat.get().strip() or "General"
            hk = entry_hk.get().strip()
            content = text_content.get("1.0", "end-1c")
            if not name:
                messagebox.showerror("Error", "Snippet name is required.", parent=modal)
                return
            self.snippet_mgr.add(name=name, content=content, category=cat, hotkey=hk)
            on_modal_close()
            self._refresh_snippets_list()
            self._register_hotkeys()
            self.log_activity(f"Snippet '{name}' created.")

        btn_save = ctk.CTkButton(
            modal,
            text="Save Snippet",
            command=save,
            width=150,
            height=HEIGHT_BTN_PRIMARY,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=RADIUS_BTN_SECONDARY,
            font=FONT_LABEL_BOLD,
        )
        btn_save.pack(pady=GAP_LG)

    def _import_snippets_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if path:
            try:
                cnt = self.snippet_mgr.import_json(Path(path))
                messagebox.showinfo("Import Success", f"Imported {cnt} snippets successfully.")
                self._refresh_snippets_list()
            except Exception as e:
                messagebox.showerror("Import Error", f"Failed to import: {e}")

    def _export_snippets_json(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Files", "*.json")])
        if path:
            if self.snippet_mgr.export_json(Path(path)):
                messagebox.showinfo("Export Success", f"Exported snippets to {path}")
            else:
                messagebox.showerror("Export Error", "Failed to export snippets.")

    # =========================================================================
    # Stats & Settings
    # =========================================================================

    def _refresh_stats_display(self):
        s = self.stats_mgr.stats
        if "chars" in self.stat_cards:
            self.stat_cards["chars"].configure(text=f"{s.chars_typed:,}")
            self.stat_cards["words"].configure(text=f"{s.words_processed:,}")
            self.stat_cards["lines"].configure(text=f"{s.lines_processed:,}")
            self.stat_cards["time"].configure(text=f"{s.total_elapsed_seconds:.1f}s")
            self.stat_cards["wpm"].configure(text=f"{s.average_wpm} WPM")
            self.stat_cards["sessions"].configure(text=f"{s.completed_sessions}")

    def _reset_stats(self):
        if messagebox.askyesno("Confirm Reset", "Reset all session and lifetime statistics?"):
            self.stats_mgr.reset()
            self._refresh_stats_display()

    def _on_theme_changed(self, choice: str):
        ctk.set_appearance_mode(choice)

    def _save_settings_from_ui(self):
        wpm_val = int(self.wpm_slider.get()) if hasattr(self, "wpm_slider") else 65
        self.settings_mgr.update(
            theme=self.theme_opt.get(),
            sound_notifications=bool(self.sound_switch.get()) if hasattr(self, "sound_switch") else True,
            start_minimized=bool(self.min_switch.get()) if hasattr(self, "min_switch") else False,
            minimize_to_tray=bool(self.tray_switch.get()) if hasattr(self, "tray_switch") else False,
            show_floating_hud=bool(self.hud_switch.get()) if hasattr(self, "hud_switch") else True,
            auto_save=bool(self.autosave_switch.get()) if hasattr(self, "autosave_switch") else True,
            human_wpm=wpm_val,
            default_wpm=wpm_val,
            human_variance_percent=int(self.variance_slider.get()) if hasattr(self, "variance_slider") else 15,
            punctuation_pause_ms=int(self.punct_slider.get()) if hasattr(self, "punct_slider") else 150,
            paragraph_pause_ms=int(self.para_slider.get()) if hasattr(self, "para_slider") else 350,
            typo_simulation_enabled=bool(self.typo_switch.get()) if hasattr(self, "typo_switch") else False,
            typo_rate_percent=int(self.typo_rate_slider.get()) if hasattr(self, "typo_rate_slider") else 2,
            fixed_delay_ms=int(self.fixed_delay_slider.get()) if hasattr(self, "fixed_delay_slider") else 50,
            fast_cps=int(self.cps_slider.get()) if hasattr(self, "cps_slider") else 50,
            macro_speed_multiplier=float(self.macro_mult_opt.get().split("x")[0]) if hasattr(self, "macro_mult_opt") else 1.0,
            paste_wait_before_ms=int(self.paste_before_slider.get()) if hasattr(self, "paste_before_slider") else 50,
            paste_wait_after_ms=int(self.paste_after_slider.get()) if hasattr(self, "paste_after_slider") else 150,
        )
        if hasattr(self, "lbl_speed_badge") and self.lbl_speed_badge:
            self.lbl_speed_badge.configure(text=f"⚡ {wpm_val} WPM")
        self._register_hotkeys()
        self.log_activity("Settings updated and saved to local storage.")
        messagebox.showinfo("Settings Saved", "Preferences and speed tuning saved successfully.")

    # =========================================================================
    # Hotkeys Callbacks
    # =========================================================================

    def _register_hotkeys(self):
        s = self.settings_mgr.settings
        if s.global_hotkeys_enabled:
            snippet_hks = {}
            for snip in self.snippet_mgr.snippets:
                if getattr(snip, "hotkey", None):
                    snippet_hks[snip.hotkey] = lambda sc=snip.content: self._trigger_snippet(sc)

            success = self.hotkeys.start_listening(
                start_hk=s.hotkey_start,
                pause_hk=s.hotkey_pause,
                stop_hk=s.hotkey_stop,
                emergency_hk=s.hotkey_emergency,
                speed_up_hk=getattr(s, "hotkey_speed_up", "<ctrl>+<up>"),
                speed_down_hk=getattr(s, "hotkey_speed_down", "<ctrl>+<down>"),
                snippet_hotkeys=snippet_hks,
            )
            if not success and self.hotkeys.last_registration_error:
                logger.warning("Hotkey warning: %s", self.hotkeys.last_registration_error)

    def _trigger_snippet(self, content: str):
        self._ui_queue.put(lambda: self._load_and_start_snippet(content))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _load_and_start_snippet(self, content: str):
        self._switch_view("editor")
        self.text_editor.delete("1.0", "end")
        self.text_editor.insert("1.0", content)
        self._on_text_modified()
        self._start_typing()

    def _on_hotkey_start(self):
        self._ui_queue.put(self._start_typing)
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_hotkey_toggle_pause(self):
        self._ui_queue.put(self._toggle_pause)
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_hotkey_stop(self):
        self._ui_queue.put(self._stop_typing)
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_hotkey_emergency_stop(self):
        self._ui_queue.put(self._do_emergency_stop)
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _do_emergency_stop(self):
        if self._hud and self._hud.winfo_exists():
            try:
                self._hud.destroy()
            except Exception:
                pass
            self._hud = None
        self.log_activity("EMERGENCY STOP TRIGGERED! All modifier keys released.")
        self.engine.stop(is_emergency=True)

    def _on_hotkey_speed_up(self):
        new_speed = self.engine.speed_up(5)
        self._ui_queue.put(lambda: self._on_dynamic_speed_changed(new_speed))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_hotkey_speed_down(self):
        new_speed = self.engine.speed_down(5)
        self._ui_queue.put(lambda: self._on_dynamic_speed_changed(new_speed))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_dynamic_speed_changed(self, new_speed: int):
        speed_text = f"⚡ {new_speed} WPM"
        if hasattr(self, "lbl_speed_badge") and self.lbl_speed_badge:
            self.lbl_speed_badge.configure(text=speed_text)
        if hasattr(self, "wpm_slider") and self.wpm_slider:
            self.wpm_slider.set(new_speed)
        if hasattr(self, "lbl_wpm_val") and self.lbl_wpm_val:
            self.lbl_wpm_val.configure(text=f"{new_speed} WPM")
        if self._hud and self._hud.winfo_exists():
            self._hud.lbl_speed.configure(text=f"{new_speed} WPM")
        self.log_activity(f"Dynamic speed adjusted: {new_speed} WPM")

    def _on_close(self):
        self._is_alive = False
        if hasattr(self, '_after_id') and self._after_id and self.root:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

        if hasattr(self, '_resize_after_id') and self._resize_after_id and self.root:
            try:
                self.root.after_cancel(self._resize_after_id)
            except Exception:
                pass
            self._resize_after_id = None

        # Save window size only when normal (not iconic / minimized)
        if self.settings_mgr.settings.remember_window_size and self.root:
            try:
                if self.root.state() == "normal":
                    w = max(760, self.root.winfo_width())
                    h = max(520, self.root.winfo_height())
                    self.settings_mgr.update(window_width=w, window_height=h)
            except Exception:
                pass

        self.hotkeys.stop_listening()
        self.engine.stop()

        if hasattr(self, '_icon_photo') and self._icon_photo:
            try:
                photo = getattr(self._icon_photo, '_PhotoImage__photo', None)
                if photo and hasattr(photo, 'name'):
                    photo.name = None
                if hasattr(self._icon_photo, 'name'):
                    self._icon_photo.name = None
            except Exception:
                pass
            self._icon_photo = None
        self.header_logo_img = None
        self.about_logo_img = None

        if self.root:
            try:
                self.root.update_idletasks()
            except Exception:
                pass
            try:
                self.root.destroy()
            except Exception:
                pass

    def run(self):
        if self.root:
            self.root.mainloop()
