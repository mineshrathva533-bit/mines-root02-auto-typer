"""
Desktop User Interface for Mines.Root02.
Built with CustomTkinter for a modern, native-feeling Windows desktop experience.
Features clean, minimal Park UI-inspired light theme, pure white surfaces,
dark charcoal primary actions, elegant spacing, and thread-safe UI scheduling.
"""

import logging
from pathlib import Path
import queue
import threading
import time
from typing import Optional

logger = logging.getLogger("Mines.Root02.UI")

try:
    import customtkinter as ctk
    import tkinter as tk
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
# Park UI Design System Color Tokens (Light Enterprise Palette)
# =============================================================================
COLOR_APP_BG = "#F4F5F7"          # Main application workspace background
COLOR_SIDEBAR_BG = "#FFFFFF"      # Sidebar background
COLOR_TOOLBAR_BG = "#FFFFFF"      # Toolbar background
COLOR_CARD_BG = "#FFFFFF"         # Card and panel background
COLOR_BORDER = "#E5E7EB"          # Subtle grey border
COLOR_TEXT_PRIMARY = "#17191C"    # High contrast primary text
COLOR_TEXT_SECONDARY = "#667085"  # Clean secondary text
COLOR_TEXT_MUTED = "#98A2B3"      # Supporting muted text
COLOR_BTN_PRIMARY_BG = "#252B33"  # Dark charcoal primary button
COLOR_BTN_PRIMARY_TEXT = "#FFFFFF"# White text on primary button
COLOR_BTN_PRIMARY_HOVER = "#17191C"# Deep charcoal hover
COLOR_BTN_SECONDARY_BG = "#FFFFFF"# White secondary button
COLOR_BTN_SECONDARY_TEXT = "#17191C"
COLOR_BTN_SECONDARY_HOVER = "#F3F4F6"
COLOR_NAV_SELECTED_BG = "#E9ECEF" # Selected sidebar item background
COLOR_NAV_SELECTED_TEXT = "#17191C"
COLOR_HOVER_BG = "#F3F4F6"        # Subtle hover background
COLOR_SUCCESS = "#15803D"         # Forest green success
COLOR_SUCCESS_BG = "#F0FDF4"      # Soft green surface
COLOR_SUCCESS_BORDER = "#DCFCE7"
COLOR_WARNING = "#D97706"         # Warm amber warning
COLOR_WARNING_BG = "#FFFBEB"      # Soft amber surface
COLOR_WARNING_BORDER = "#FEF3C7"
COLOR_DANGER = "#DC2626"          # Crimson danger
COLOR_DANGER_BG = "#FEF2F2"       # Soft red surface
COLOR_DANGER_BORDER = "#FEE2E2"
COLOR_DISABLED_BG = "#E5E7EB"     # Disabled surface
COLOR_DISABLED_TEXT = "#98A2B3"   # Disabled text


class AutoTyperApp:
    """
    Main desktop application window and UI controller.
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
        )

        self.root = None
        self._current_view = "editor"
        self._ui_queue = queue.Queue()
        self._is_alive = True

        if HAS_CTK:
            self._setup_window()
            self._build_ui()
            self._register_hotkeys()
            self._schedule_queue_processing()

    def _setup_window(self):
        # Enforce light mode as default for clean, professional Park UI
        theme_mode = self.settings_mgr.settings.theme if self.settings_mgr.settings.theme in ("light", "dark", "system") else "light"
        ctk.set_appearance_mode(theme_mode)
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title("Mines.Root02 — Auto Typer")
        self.root.configure(fg_color=COLOR_APP_BG)

        w = self.settings_mgr.settings.window_width
        h = self.settings_mgr.settings.window_height
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(920, 640)

        # Set application icon
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
        if icon_path.exists():
            try:
                self.root.iconbitmap(str(icon_path))
            except Exception as e:
                logger.debug("Could not set iconbitmap: %s", e)

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # Master grid layout
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        # 1. Header Bar
        self._build_header()

        # 2. Sidebar Navigation
        self._build_sidebar()

        # 3. Main Content Container
        self.content_frame = ctk.CTkFrame(self.root, corner_radius=0, fg_color="transparent")
        self.content_frame.grid(row=1, column=1, sticky="nsew", padx=16, pady=12)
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
        self._build_about_view()

        # Show initial view
        self._switch_view("editor")

    def _build_header(self):
        header = ctk.CTkFrame(
            self.root,
            height=54,
            corner_radius=0,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        # App branding
        brand_frame = ctk.CTkFrame(header, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=16, pady=10, sticky="w")

        # Monogram badge
        monogram = ctk.CTkLabel(
            brand_frame,
            text="MR",
            font=("Segoe UI", 12, "bold"),
            text_color="#FFFFFF",
            fg_color=COLOR_BTN_PRIMARY_BG,
            corner_radius=6,
            width=28,
            height=28,
        )
        monogram.pack(side="left", padx=(0, 10))

        title_label = ctk.CTkLabel(
            brand_frame,
            text="Mines.Root02",
            font=("Segoe UI", 15, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        title_label.pack(side="left", padx=(0, 8))

        version_badge = ctk.CTkLabel(
            brand_frame,
            text="v1.0.0 • Desktop Auto Typer",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_SECONDARY,
            fg_color=COLOR_APP_BG,
            corner_radius=6,
            padx=8,
            pady=2,
        )
        version_badge.pack(side="left")

        # Status Pill
        self.status_pill = ctk.CTkLabel(
            header,
            text="● IDLE",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_SUCCESS,
            fg_color=COLOR_SUCCESS_BG,
            corner_radius=12,
            padx=14,
            pady=4,
        )
        self.status_pill.grid(row=0, column=1, padx=20, pady=10, sticky="e")

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self.root,
            width=210,
            corner_radius=0,
            fg_color=COLOR_SIDEBAR_BG,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        sidebar.grid(row=1, column=0, sticky="nsew")
        sidebar.grid_rowconfigure(8, weight=1)

        nav_header = ctk.CTkLabel(
            sidebar,
            text="NAVIGATION",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        nav_header.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")

        nav_items = [
            ("editor", "📝 Text Editor"),
            ("snippets", "📑 Saved Snippets"),
            ("stats", "📊 Session Stats"),
            ("shortcuts", "⌨️ Shortcuts"),
            ("settings", "⚙️ Settings"),
            ("about", "ℹ️ About & Security"),
        ]

        self.nav_buttons = {}
        for idx, (view_id, label) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                font=("Segoe UI", 12),
                height=36,
                fg_color="transparent",
                text_color=COLOR_TEXT_SECONDARY,
                hover_color=COLOR_HOVER_BG,
                corner_radius=8,
                command=lambda v=view_id: self._switch_view(v),
            )
            btn.grid(row=idx, column=0, padx=12, pady=2, sticky="ew")
            self.nav_buttons[view_id] = btn

        # Bottom offline privacy card in sidebar
        privacy_card = ctk.CTkFrame(
            sidebar,
            fg_color=COLOR_APP_BG,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        privacy_card.grid(row=9, column=0, padx=12, pady=14, sticky="ew")

        priv_lbl = ctk.CTkLabel(
            privacy_card,
            text="🔒 100% Offline & Private",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_SUCCESS,
            anchor="w",
        )
        priv_lbl.pack(padx=10, pady=(8, 2), anchor="w")

        priv_desc = ctk.CTkLabel(
            privacy_card,
            text="No cloud, no database.\nIn-memory execution only.",
            font=("Segoe UI", 10),
            text_color=COLOR_TEXT_SECONDARY,
            justify="left",
            anchor="w",
        )
        priv_desc.pack(padx=10, pady=(0, 8), anchor="w")

    def _build_footer(self):
        footer = ctk.CTkFrame(
            self.root,
            height=32,
            corner_radius=0,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        footer.grid_columnconfigure(2, weight=1)

        offline_tag = ctk.CTkLabel(
            footer,
            text="🔒 100% Offline & Private",
            font=("Segoe UI", 10, "bold"),
            text_color=COLOR_SUCCESS,
        )
        offline_tag.grid(row=0, column=0, padx=16, pady=4, sticky="w")

        self.footer_mode = ctk.CTkLabel(
            footer,
            text="Mode: Exact Paste Mode",
            font=("Segoe UI", 10),
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.footer_mode.grid(row=0, column=1, padx=12, pady=4, sticky="w")

        shortcuts_hint = ctk.CTkLabel(
            footer,
            text="Hotkeys: F6 Start | F7 Pause | ESC Stop | Ctrl+Shift+Esc Emergency Stop",
            font=("Segoe UI", 10),
            text_color=COLOR_TEXT_SECONDARY,
        )
        shortcuts_hint.grid(row=0, column=2, padx=16, pady=4, sticky="e")

    # =========================================================================
    # Views
    # =========================================================================

    def _build_editor_view(self):
        self.view_editor = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_editor.grid_columnconfigure(0, weight=1)
        self.view_editor.grid_rowconfigure(1, weight=1)

        # Editor Toolbar
        toolbar = ctk.CTkFrame(
            self.view_editor,
            fg_color=COLOR_TOOLBAR_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
            height=44,
        )
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        btn_paste = ctk.CTkButton(
            toolbar,
            text="📋 Paste Clipboard",
            width=130,
            height=30,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11, "bold"),
            command=self._paste_clipboard,
        )
        btn_paste.pack(side="left", padx=6, pady=6)

        btn_clear = ctk.CTkButton(
            toolbar,
            text="🗑️ Clear",
            width=80,
            height=30,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11),
            command=self._clear_editor,
        )
        btn_clear.pack(side="left", padx=4, pady=6)

        btn_import = ctk.CTkButton(
            toolbar,
            text="📂 Import TXT",
            width=110,
            height=30,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11),
            command=self._import_txt,
        )
        btn_import.pack(side="left", padx=4, pady=6)

        btn_export = ctk.CTkButton(
            toolbar,
            text="💾 Export TXT",
            width=110,
            height=30,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11),
            command=self._export_txt,
        )
        btn_export.pack(side="left", padx=4, pady=6)

        # Quick Macro Buttons
        macro_label = ctk.CTkLabel(
            toolbar,
            text="Tokens:",
            font=("Segoe UI", 11, "bold"),
            text_color=COLOR_TEXT_SECONDARY,
        )
        macro_label.pack(side="left", padx=(12, 4))

        for token in ["{ENTER}", "{TAB}", "{SPACE}", "{BACKSPACE}", "{DELAY 500}"]:
            btn_token = ctk.CTkButton(
                toolbar,
                text=token,
                width=65,
                height=26,
                font=("Consolas", 10),
                fg_color=COLOR_APP_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                hover_color=COLOR_BTN_PRIMARY_BG,
                text_color=COLOR_TEXT_PRIMARY,
                corner_radius=6,
                command=lambda t=token: self._insert_macro_token(t),
            )
            btn_token.pack(side="left", padx=2)

        btn_preview = ctk.CTkButton(
            toolbar,
            text="🔍 Preview Macro",
            width=115,
            height=28,
            font=("Segoe UI", 11),
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            command=self._show_macro_preview,
        )
        btn_preview.pack(side="right", padx=8)

        # Editor Text Area (Pure White Surface)
        editor_box = ctk.CTkFrame(
            self.view_editor,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
        )
        editor_box.grid(row=1, column=0, sticky="nsew")
        editor_box.grid_columnconfigure(0, weight=1)
        editor_box.grid_rowconfigure(0, weight=1)

        self.text_editor = ctk.CTkTextbox(
            editor_box,
            font=("Consolas", 13),
            fg_color="#FFFFFF",
            text_color=COLOR_TEXT_PRIMARY,
            wrap="word",
            corner_radius=8,
            border_width=0,
        )
        self.text_editor.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        self.text_editor.bind("<KeyRelease>", self._on_text_modified)
        self.text_editor.bind("<ButtonRelease>", self._on_text_modified)
        self.text_editor.bind("<<Paste>>", lambda e: self.root.after(10, self._on_text_modified))
        self.text_editor.bind("<<Cut>>", lambda e: self.root.after(10, self._on_text_modified))
        self.text_editor.bind("<FocusIn>", self._on_text_modified)
        if hasattr(self.text_editor, "_textbox"):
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
            fg_color="#FAFAFA",
            height=28,
            corner_radius=0,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        metrics_bar.grid(row=1, column=0, sticky="ew")

        self.label_char_count = ctk.CTkLabel(
            metrics_bar,
            text="Characters: 0",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.label_char_count.pack(side="left", padx=14)

        self.label_word_count = ctk.CTkLabel(
            metrics_bar,
            text="Words: 0",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.label_word_count.pack(side="left", padx=14)

        self.label_line_count = ctk.CTkLabel(
            metrics_bar,
            text="Lines: 0",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.label_line_count.pack(side="left", padx=14)

        guarantee_lbl = ctk.CTkLabel(
            metrics_bar,
            text="Exact Preservation • Gujarati & UTF-8 Supported",
            font=("Segoe UI", 10),
            text_color=COLOR_TEXT_MUTED,
        )
        guarantee_lbl.pack(side="right", padx=14)

        # Typing Controls Panel
        controls_panel = ctk.CTkFrame(
            self.view_editor,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
        )
        controls_panel.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        controls_panel.grid_columnconfigure(4, weight=1)

        # Mode selector
        mode_label = ctk.CTkLabel(
            controls_panel,
            text="Mode:",
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        mode_label.grid(row=0, column=0, padx=(14, 4), pady=12, sticky="w")

        self.mode_selector = ctk.CTkOptionMenu(
            controls_panel,
            values=[
                "Exact Paste Mode",
                "Human-Paced Mode",
                "Fixed-Interval Mode",
                "Fast Mode",
                "Macro Mode",
            ],
            width=170,
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color="#D1D5DB",
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color=COLOR_HOVER_BG,
            corner_radius=8,
            command=self._on_mode_selected,
        )
        self.mode_selector.set("Exact Paste Mode")
        self.mode_selector.grid(row=0, column=1, padx=4, pady=12, sticky="w")

        # Countdown selector
        cd_label = ctk.CTkLabel(
            controls_panel,
            text="Countdown:",
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        cd_label.grid(row=0, column=2, padx=(14, 4), pady=12, sticky="w")

        self.countdown_selector = ctk.CTkOptionMenu(
            controls_panel,
            values=["0 sec", "2 sec", "3 sec", "5 sec", "10 sec"],
            width=100,
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color="#D1D5DB",
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color=COLOR_HOVER_BG,
            corner_radius=8,
        )
        self.countdown_selector.set("3 sec")
        self.countdown_selector.grid(row=0, column=3, padx=4, pady=12, sticky="w")

        # Action Buttons
        btn_frame = ctk.CTkFrame(controls_panel, fg_color="transparent")
        btn_frame.grid(row=0, column=4, padx=14, pady=12, sticky="e")

        self.btn_start = ctk.CTkButton(
            btn_frame,
            text="▶ Start Typing (F6)",
            font=("Segoe UI", 12, "bold"),
            fg_color=COLOR_DISABLED_BG,
            text_color=COLOR_DISABLED_TEXT,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            width=145,
            height=34,
            corner_radius=8,
            state="disabled",
            command=self._start_typing,
        )
        self.btn_start.pack(side="left", padx=4)

        self.btn_pause = ctk.CTkButton(
            btn_frame,
            text="⏸ Pause (F7)",
            font=("Segoe UI", 12),
            fg_color=COLOR_DISABLED_BG,
            text_color=COLOR_DISABLED_TEXT,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_HOVER_BG,
            width=105,
            height=34,
            corner_radius=8,
            state="disabled",
            command=self._toggle_pause,
        )
        self.btn_pause.pack(side="left", padx=4)

        self.btn_stop = ctk.CTkButton(
            btn_frame,
            text="⏹ Stop (ESC)",
            font=("Segoe UI", 12),
            fg_color=COLOR_DISABLED_BG,
            text_color=COLOR_DISABLED_TEXT,
            hover_color=COLOR_DANGER_BG,
            width=105,
            height=34,
            corner_radius=8,
            state="disabled",
            command=self._stop_typing,
        )
        self.btn_stop.pack(side="left", padx=4)

        # Progress Strip
        progress_strip = ctk.CTkFrame(controls_panel, fg_color="transparent")
        progress_strip.grid(row=1, column=0, columnspan=5, sticky="ew", padx=14, pady=(0, 12))
        progress_strip.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(
            progress_strip,
            fg_color=COLOR_BORDER,
            progress_color=COLOR_BTN_PRIMARY_BG,
            corner_radius=4,
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        self.progress_status_label = ctk.CTkLabel(
            progress_strip,
            text="Ready. Enter or paste text, select mode, and press Start.",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_SECONDARY,
        )
        self.progress_status_label.grid(row=1, column=0, sticky="w")

        self.progress_counter_label = ctk.CTkLabel(
            progress_strip,
            text="0 / 0 chars (0%)",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_PRIMARY,
        )
        self.progress_counter_label.grid(row=1, column=0, sticky="e")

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
            corner_radius=10,
            height=46,
        )
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        btn_add = ctk.CTkButton(
            top_bar,
            text="➕ New Snippet",
            width=125,
            height=32,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=8,
            font=("Segoe UI", 11, "bold"),
            command=self._open_new_snippet_modal,
        )
        btn_add.pack(side="left", padx=8, pady=7)

        btn_import_snips = ctk.CTkButton(
            top_bar,
            text="📥 Import JSON",
            width=110,
            height=32,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11),
            command=self._import_snippets_json,
        )
        btn_import_snips.pack(side="left", padx=4, pady=7)

        btn_export_snips = ctk.CTkButton(
            top_bar,
            text="📤 Export JSON",
            width=110,
            height=32,
            fg_color=COLOR_BTN_SECONDARY_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
            font=("Segoe UI", 11),
            command=self._export_snippets_json,
        )
        btn_export_snips.pack(side="left", padx=4, pady=7)

        self.snippet_search_entry = ctk.CTkEntry(
            top_bar,
            placeholder_text="🔍 Search snippets...",
            width=230,
            height=32,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
        )
        self.snippet_search_entry.pack(side="right", padx=8, pady=7)
        self.snippet_search_entry.bind("<KeyRelease>", lambda e: self._refresh_snippets_list())

        # Category Filter Bar
        self.category_bar = ctk.CTkScrollableFrame(self.view_snippets, orientation="horizontal", height=40, fg_color="transparent")
        self.category_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._selected_category = "All"

        # Scrollable Snippet Cards
        self.snippets_scroll = ctk.CTkScrollableFrame(
            self.view_snippets,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
        )
        self.snippets_scroll.grid(row=2, column=0, sticky="nsew")
        self.snippets_scroll.grid_columnconfigure(0, weight=1)

    def _build_stats_view(self):
        self.view_stats = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_stats.grid_columnconfigure((0, 1, 2), weight=1)

        # Header title
        title = ctk.CTkLabel(
            self.view_stats,
            text="Session & Lifetime Statistics",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 14))

        # KPI Cards
        self.stat_cards = {}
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
                corner_radius=10,
            )
            card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")

            lbl_title = ctk.CTkLabel(card, text=label, font=("Segoe UI", 12), text_color=COLOR_TEXT_SECONDARY)
            lbl_title.pack(anchor="w", padx=16, pady=(14, 4))

            lbl_val = ctk.CTkLabel(card, text=default_val, font=("Segoe UI", 26, "bold"), text_color=COLOR_TEXT_PRIMARY)
            lbl_val.pack(anchor="w", padx=16)

            lbl_desc = ctk.CTkLabel(card, text=desc, font=("Segoe UI", 10), text_color=COLOR_TEXT_MUTED)
            lbl_desc.pack(anchor="w", padx=16, pady=(4, 14))

            self.stat_cards[k] = lbl_val

        # Reset Stats Button
        btn_reset = ctk.CTkButton(
            self.view_stats,
            text="🔄 Reset All Statistics",
            fg_color=COLOR_DANGER_BG,
            border_width=1,
            border_color=COLOR_DANGER_BORDER,
            hover_color=COLOR_DANGER_BORDER,
            text_color=COLOR_DANGER,
            corner_radius=8,
            width=180,
            height=32,
            command=self._reset_stats,
        )
        btn_reset.grid(row=3, column=0, sticky="w", padx=8, pady=20)

    def _build_shortcuts_view(self):
        self.view_shortcuts = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_shortcuts.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self.view_shortcuts,
            text="Global Keyboard Shortcuts",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.pack(anchor="w", pady=(0, 6))

        info = ctk.CTkLabel(
            self.view_shortcuts,
            text="Global shortcuts work system-wide even when Mines.Root02 is minimized or unfocused.\n"
                 "Ensure hotkeys do not conflict with reserved Windows system shortcuts.",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_SECONDARY,
            justify="left",
        )
        info.pack(anchor="w", pady=(0, 16))

        # Hotkey Table
        table_frame = ctk.CTkFrame(
            self.view_shortcuts,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
        )
        table_frame.pack(fill="x", pady=6)
        table_frame.grid_columnconfigure(1, weight=1)

        shortcuts = [
            ("Start Typing", "F6", "Triggers countdown and begins typing active text into focused window."),
            ("Pause / Resume", "F7", "Temporarily pauses keystrokes without losing character progress."),
            ("Stop Typing", "Escape", "Halts typing and resets the engine to IDLE."),
            ("Emergency Stop", "Ctrl+Shift+Escape", "Immediately cuts all typing threads and releases simulated modifier keys."),
        ]

        for idx, (action, key, desc) in enumerate(shortcuts):
            act_lbl = ctk.CTkLabel(table_frame, text=action, font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY)
            act_lbl.grid(row=idx, column=0, padx=16, pady=12, sticky="w")

            key_pill = ctk.CTkLabel(
                table_frame,
                text=key,
                font=("Consolas", 11, "bold"),
                fg_color=COLOR_APP_BG,
                text_color=COLOR_TEXT_PRIMARY,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=6,
                padx=10,
                pady=3,
            )
            key_pill.grid(row=idx, column=1, padx=10, pady=12, sticky="w")

            desc_lbl = ctk.CTkLabel(table_frame, text=desc, font=("Segoe UI", 11), text_color=COLOR_TEXT_SECONDARY)
            desc_lbl.grid(row=idx, column=2, padx=16, pady=12, sticky="w")

    def _build_settings_view(self):
        self.view_settings = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_settings.grid_columnconfigure((0, 1), weight=1)

        title = ctk.CTkLabel(
            self.view_settings,
            text="Application Settings",
            font=("Segoe UI", 18, "bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        settings_box = ctk.CTkScrollableFrame(
            self.view_settings,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
            height=460,
        )
        settings_box.grid(row=1, column=0, columnspan=2, sticky="nsew")
        settings_box.grid_columnconfigure(1, weight=1)

        s = self.settings_mgr.settings

        # Theme
        ctk.CTkLabel(settings_box, text="Interface Theme:", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=0, column=0, padx=16, pady=10, sticky="w")
        self.theme_opt = ctk.CTkOptionMenu(
            settings_box,
            values=["light", "dark", "system"],
            fg_color=COLOR_BTN_SECONDARY_BG,
            button_color=COLOR_BORDER,
            button_hover_color="#D1D5DB",
            text_color=COLOR_TEXT_PRIMARY,
            dropdown_fg_color=COLOR_CARD_BG,
            dropdown_text_color=COLOR_TEXT_PRIMARY,
            dropdown_hover_color=COLOR_HOVER_BG,
            corner_radius=8,
            command=self._on_theme_changed,
        )
        self.theme_opt.set(s.theme)
        self.theme_opt.grid(row=0, column=1, padx=16, pady=10, sticky="w")

        # Typing Speed (WPM)
        ctk.CTkLabel(settings_box, text="Default Human Speed (WPM):", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=1, column=0, padx=16, pady=10, sticky="w")
        self.wpm_slider = ctk.CTkSlider(
            settings_box,
            from_=20,
            to=150,
            number_of_steps=130,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_BTN_PRIMARY_BG,
            fg_color=COLOR_BORDER,
        )
        self.wpm_slider.set(s.default_wpm)
        self.wpm_slider.grid(row=1, column=1, padx=16, pady=10, sticky="ew")

        # Punctuation pause ms
        ctk.CTkLabel(settings_box, text="Punctuation Pause (ms):", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=2, column=0, padx=16, pady=10, sticky="w")
        self.punct_slider = ctk.CTkSlider(
            settings_box,
            from_=50,
            to=1000,
            number_of_steps=95,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_BTN_PRIMARY_BG,
            fg_color=COLOR_BORDER,
        )
        self.punct_slider.set(s.punctuation_pause_ms)
        self.punct_slider.grid(row=2, column=1, padx=16, pady=10, sticky="ew")

        # Paragraph pause ms
        ctk.CTkLabel(settings_box, text="Paragraph Pause (ms):", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=3, column=0, padx=16, pady=10, sticky="w")
        self.para_slider = ctk.CTkSlider(
            settings_box,
            from_=100,
            to=2000,
            number_of_steps=190,
            button_color=COLOR_BTN_PRIMARY_BG,
            button_hover_color=COLOR_BTN_PRIMARY_HOVER,
            progress_color=COLOR_BTN_PRIMARY_BG,
            fg_color=COLOR_BORDER,
        )
        self.para_slider.set(s.paragraph_pause_ms)
        self.para_slider.grid(row=3, column=1, padx=16, pady=10, sticky="ew")

        # Sound toggle
        ctk.CTkLabel(settings_box, text="Audio Cues (on complete/stop):", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=4, column=0, padx=16, pady=10, sticky="w")
        self.sound_switch = ctk.CTkSwitch(
            settings_box,
            text="Enabled",
            progress_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
        )
        if s.sound_notifications:
            self.sound_switch.select()
        else:
            self.sound_switch.deselect()
        self.sound_switch.grid(row=4, column=1, padx=16, pady=10, sticky="w")

        # Start minimized
        ctk.CTkLabel(settings_box, text="Start Minimized:", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=5, column=0, padx=16, pady=10, sticky="w")
        self.min_switch = ctk.CTkSwitch(
            settings_box,
            text="Start in system tray / taskbar",
            progress_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
        )
        if s.start_minimized:
            self.min_switch.select()
        else:
            self.min_switch.deselect()
        self.min_switch.grid(row=5, column=1, padx=16, pady=10, sticky="w")

        # Auto-save
        ctk.CTkLabel(settings_box, text="Auto-Save Settings & Snippets:", font=("Segoe UI", 13, "bold"), text_color=COLOR_TEXT_PRIMARY).grid(row=6, column=0, padx=16, pady=10, sticky="w")
        self.autosave_switch = ctk.CTkSwitch(
            settings_box,
            text="Persist immediately on changes",
            progress_color=COLOR_BTN_PRIMARY_BG,
            text_color=COLOR_TEXT_PRIMARY,
        )
        if s.auto_save:
            self.autosave_switch.select()
        else:
            self.autosave_switch.deselect()
        self.autosave_switch.grid(row=6, column=1, padx=16, pady=10, sticky="w")

        # Save Button
        btn_save = ctk.CTkButton(
            self.view_settings,
            text="💾 Save Settings",
            width=160,
            height=34,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=8,
            font=("Segoe UI", 12, "bold"),
            command=self._save_settings_from_ui,
        )
        btn_save.grid(row=2, column=0, sticky="w", pady=14)

    def _build_about_view(self):
        self.view_about = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.view_about.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(self.view_about, text="About Mines.Root02", font=("Segoe UI", 20, "bold"), text_color=COLOR_TEXT_PRIMARY)
        title.pack(anchor="w", pady=(0, 6))

        ver = ctk.CTkLabel(self.view_about, text="Version 1.0.0 — Desktop Auto Typer", font=("Segoe UI", 12), text_color=COLOR_TEXT_SECONDARY)
        ver.pack(anchor="w", pady=(0, 16))

        box = ctk.CTkFrame(
            self.view_about,
            fg_color=COLOR_CARD_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=10,
        )
        box.pack(fill="x", pady=6)

        about_text = (
            "Mines.Root02 is an offline, lightweight Windows desktop application designed for productivity, "
            "repetitive text entry, and macro execution.\n\n"
            "Key Principles:\n"
            "• Developer & Publisher: Mines.Root02\n"
            "• Version: 1.0.0\n"
            "• Completely Free: No subscriptions, accounts, activations, or paid features.\n"
            "• 100% Offline: Zero telemetry, zero analytics, zero network connections.\n"
            "• Standard Windows User: Never requests Administrator rights or UAC elevation.\n"
            "• Safety Guaranteed: Automatic modifier release and interruptible state machine.\n\n"
            f"{explain_windows_uipi_limitation()}"
        )

        lbl = ctk.CTkLabel(box, text=about_text, font=("Segoe UI", 12), text_color=COLOR_TEXT_PRIMARY, justify="left", wraplength=700)
        lbl.pack(padx=20, pady=20, anchor="w")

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
            "about": self.view_about,
        }

        for k, f in views.items():
            if k == view_name:
                f.grid(row=0, column=0, sticky="nsew")
            else:
                f.grid_forget()

        # Update sidebar button states: active gets #E9ECEF, inactive gets transparent
        for k, btn in self.nav_buttons.items():
            if k == view_name:
                btn.configure(
                    fg_color=COLOR_NAV_SELECTED_BG,
                    text_color=COLOR_NAV_SELECTED_TEXT,
                    font=("Segoe UI", 12, "bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLOR_TEXT_SECONDARY,
                    font=("Segoe UI", 12, "normal"),
                )

        if view_name == "snippets":
            self._refresh_snippets_list()
        elif view_name == "stats":
            self._refresh_stats_display()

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
                fg_color="#16a34a",
                hover_color="#15803d",
                text_color="#ffffff",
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
                messagebox.showerror("Import Error", f"Failed to read file: {e}")

    def _export_txt(self):
        content = self.text_editor.get("1.0", "end-1c")
        if not content:
            messagebox.showwarning("Export Warning", "Text editor is empty.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if path:
            try:
                write_text_file(Path(path), content)
                messagebox.showinfo("Export Successful", f"Saved successfully to {path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to save file: {e}")

    def _insert_macro_token(self, token: str):
        self.text_editor.insert("insert", token)
        self._on_text_modified()

    def _show_macro_preview(self):
        content = self.text_editor.get("1.0", "end-1c")
        previews = generate_macro_preview(content)
        preview_text = "\n".join(previews)

        win = ctk.CTkToplevel(self.root)
        win.title("Interpreted Macro Execution Plan — Mines.Root02")
        win.geometry("560x440")
        win.configure(fg_color=COLOR_APP_BG)
        win.transient(self.root)
        win.lift()

        box = ctk.CTkTextbox(
            win,
            font=("Consolas", 12),
            fg_color="#FFFFFF",
            text_color=COLOR_TEXT_PRIMARY,
            border_width=1,
            border_color=COLOR_BORDER,
            corner_radius=8,
            wrap="word",
        )
        box.pack(fill="both", expand=True, padx=16, pady=16)
        box.insert("1.0", preview_text)
        box.configure(state="disabled")

    def _on_mode_selected(self, choice: str):
        self.footer_mode.configure(text=f"Mode: {choice}")

    def _start_typing(self):
        # If currently paused, stop the paused session so Start begins a fresh session
        if self.engine.state == TypingState.PAUSED:
            self.engine.stop()
            time.sleep(0.05)

        # Prevent duplicate starting if actively running
        if self.engine.is_running():
            logger.warning("Cannot start: typing session is already active.")
            return

        content = self.text_editor.get("1.0", "end-1c")
        if not content or not content.strip():
            messagebox.showwarning("Empty Editor", "The editor is empty. Please enter or paste text to type.")
            return

        mode_str = self.mode_selector.get().lower().replace(" ", "").replace("-", "")

        mode_map = {
            "exactpastemode": TypingMode.EXACT_PASTE,
            "pastemode": TypingMode.EXACT_PASTE,
            "paste": TypingMode.EXACT_PASTE,
            "humanpacedmode": TypingMode.HUMAN_PACED,
            "humanlike": TypingMode.HUMAN_PACED,
            "human": TypingMode.HUMAN_PACED,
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

        import os
        cfg = EngineConfig(
            mode=mode,
            wpm=int(self.wpm_slider.get() if hasattr(self, "wpm_slider") else 65),
            countdown_seconds=cd_secs,
            fixed_delay_ms=int(self.settings_mgr.settings.fixed_delay_ms),
            punctuation_pause_ms=int(self.punct_slider.get() if hasattr(self, "punct_slider") else 220),
            paragraph_pause_ms=int(self.para_slider.get() if hasattr(self, "para_slider") else 450),
            wait_for_target_focus=True,
            app_pid=os.getpid(),
        )

        self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
        self.btn_pause.configure(
            state="normal" if cd_secs == 0 else "disabled",
            text="⏸ Pause (F7)",
            fg_color=COLOR_BTN_SECONDARY_BG if cd_secs == 0 else COLOR_DISABLED_BG,
            border_width=1,
            border_color=COLOR_BORDER,
            hover_color=COLOR_HOVER_BG,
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

        self.engine.start(content, cfg)

    def _toggle_pause(self):
        self.engine.toggle_pause()

    def _stop_typing(self):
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
            TypingState.IDLE: (COLOR_SUCCESS, COLOR_SUCCESS_BG),
            TypingState.COUNTDOWN: (COLOR_WARNING, COLOR_WARNING_BG),
            TypingState.TYPING: (COLOR_TEXT_PRIMARY, COLOR_NAV_SELECTED_BG),
            TypingState.PAUSED: (COLOR_WARNING, COLOR_WARNING_BG),
            TypingState.STOPPING: (COLOR_DANGER, COLOR_DANGER_BG),
            TypingState.COMPLETED: (COLOR_SUCCESS, COLOR_SUCCESS_BG),
            TypingState.ERROR: (COLOR_DANGER, COLOR_DANGER_BG),
        }

        fg, bg = colors.get(state, (COLOR_SUCCESS, COLOR_SUCCESS_BG))
        self.status_pill.configure(text=f"● {state.value}", text_color=fg, fg_color=bg)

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
                border_color=COLOR_BORDER,
                hover_color=COLOR_HOVER_BG,
                text_color=COLOR_TEXT_PRIMARY,
            )
            self.btn_stop.configure(state="normal", fg_color=COLOR_DANGER, hover_color="#B91C1C", text_color="#FFFFFF")
        elif state == TypingState.PAUSED:
            self.btn_start.configure(state="disabled", fg_color=COLOR_DISABLED_BG, text_color=COLOR_DISABLED_TEXT)
            self.btn_pause.configure(
                state="normal",
                text="▶ Resume (F7)",
                fg_color=COLOR_BTN_PRIMARY_BG,
                hover_color=COLOR_BTN_PRIMARY_HOVER,
                text_color=COLOR_BTN_PRIMARY_TEXT,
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
                    fg_color="#16a34a",
                    hover_color="#15803d",
                    text_color="#ffffff",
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

    def _thread_safe_finished(self, chars: int, words: int = 0, lines: int = 0, elapsed: float = 0.0):
        self._ui_queue.put(lambda: self._apply_finished(chars, words, lines, elapsed))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _apply_finished(self, chars: int, words: int = 0, lines: int = 0, elapsed: float = 0.0):
        self.stats_mgr.record_session(chars, words, lines, elapsed)
        self._refresh_stats_display()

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
                height=26,
                fg_color=COLOR_NAV_SELECTED_BG if is_active else COLOR_CARD_BG,
                hover_color=COLOR_HOVER_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                text_color=COLOR_NAV_SELECTED_TEXT if is_active else COLOR_TEXT_SECONDARY,
                corner_radius=6,
                font=("Segoe UI", 10, "bold" if is_active else "normal"),
                command=lambda c=cat: self._set_snippet_category(c),
            )
            btn.pack(side="left", padx=3)

        if not snippets:
            empty_lbl = ctk.CTkLabel(
                self.snippets_scroll,
                text="No snippets match your search.",
                text_color=COLOR_TEXT_MUTED,
                font=("Segoe UI", 12),
            )
            empty_lbl.pack(pady=30)
            return

        for s in snippets:
            card = ctk.CTkFrame(
                self.snippets_scroll,
                fg_color=COLOR_CARD_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=10,
            )
            card.pack(fill="x", padx=6, pady=4)
            card.grid_columnconfigure(1, weight=1)

            # Left meta
            lbl_name = ctk.CTkLabel(
                card,
                text=s.name,
                font=("Segoe UI", 13, "bold"),
                text_color=COLOR_TEXT_PRIMARY,
                anchor="w",
            )
            lbl_name.grid(row=0, column=0, padx=14, pady=(12, 2), sticky="w")

            cat_badge = ctk.CTkLabel(
                card,
                text=s.category,
                font=("Segoe UI", 10),
                fg_color=COLOR_APP_BG,
                text_color=COLOR_TEXT_SECONDARY,
                border_width=1,
                border_color=COLOR_BORDER,
                corner_radius=6,
                padx=8,
                pady=2,
            )
            cat_badge.grid(row=0, column=1, padx=6, pady=(12, 2), sticky="w")

            preview_text = s.content.replace("\n", " ")[:70]
            if len(s.content) > 70:
                preview_text += "..."
            lbl_snippet = ctk.CTkLabel(
                card,
                text=preview_text,
                font=("Consolas", 11),
                text_color=COLOR_TEXT_SECONDARY,
                anchor="w",
            )
            lbl_snippet.grid(row=1, column=0, columnspan=2, padx=14, pady=(0, 12), sticky="w")

            # Actions
            btn_box = ctk.CTkFrame(card, fg_color="transparent")
            btn_box.grid(row=0, column=2, rowspan=2, padx=12, pady=10, sticky="e")

            btn_load = ctk.CTkButton(
                btn_box,
                text="Load to Editor",
                width=105,
                height=30,
                fg_color=COLOR_BTN_PRIMARY_BG,
                hover_color=COLOR_BTN_PRIMARY_HOVER,
                text_color=COLOR_BTN_PRIMARY_TEXT,
                corner_radius=8,
                font=("Segoe UI", 11, "bold"),
                command=lambda snip=s: self._load_snippet(snip),
            )
            btn_load.pack(side="left", padx=3)

            btn_dup = ctk.CTkButton(
                btn_box,
                text="Duplicate",
                width=80,
                height=30,
                fg_color=COLOR_BTN_SECONDARY_BG,
                border_width=1,
                border_color=COLOR_BORDER,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                text_color=COLOR_TEXT_PRIMARY,
                corner_radius=8,
                font=("Segoe UI", 11),
                command=lambda sid=s.id: self._duplicate_snippet(sid),
            )
            btn_dup.pack(side="left", padx=3)

            btn_del = ctk.CTkButton(
                btn_box,
                text="Delete",
                width=68,
                height=30,
                fg_color=COLOR_DANGER_BG,
                border_width=1,
                border_color=COLOR_DANGER_BORDER,
                hover_color=COLOR_DANGER_BORDER,
                text_color=COLOR_DANGER,
                corner_radius=8,
                font=("Segoe UI", 11),
                command=lambda sid=s.id: self._delete_snippet(sid),
            )
            btn_del.pack(side="left", padx=3)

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
        modal.title("Create New Snippet — Mines.Root02")
        modal.geometry("540x460")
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

        ctk.CTkLabel(modal, text="Snippet Name:", font=("Segoe UI", 12, "bold"), text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=20, pady=(16, 2))
        entry_name = ctk.CTkEntry(
            modal,
            width=500,
            fg_color="#FFFFFF",
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
        )
        entry_name.pack(padx=20, pady=2)

        ctk.CTkLabel(modal, text="Category:", font=("Segoe UI", 12, "bold"), text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=20, pady=(10, 2))
        entry_cat = ctk.CTkEntry(
            modal,
            width=500,
            placeholder_text="e.g. Email, Automation, Code, Gujarati",
            fg_color="#FFFFFF",
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
        )
        entry_cat.pack(padx=20, pady=2)

        ctk.CTkLabel(modal, text="Snippet Content:", font=("Segoe UI", 12, "bold"), text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=20, pady=(10, 2))
        text_content = ctk.CTkTextbox(
            modal,
            width=500,
            height=180,
            font=("Consolas", 12),
            fg_color="#FFFFFF",
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=8,
        )
        text_content.pack(padx=20, pady=2)

        def save():
            name = entry_name.get().strip()
            cat = entry_cat.get().strip() or "General"
            content = text_content.get("1.0", "end-1c")
            if not name:
                messagebox.showerror("Error", "Snippet name is required.", parent=modal)
                return
            self.snippet_mgr.add(name=name, content=content, category=cat)
            on_modal_close()
            self._refresh_snippets_list()

        btn_save = ctk.CTkButton(
            modal,
            text="Save Snippet",
            command=save,
            width=140,
            height=34,
            fg_color=COLOR_BTN_PRIMARY_BG,
            hover_color=COLOR_BTN_PRIMARY_HOVER,
            text_color=COLOR_BTN_PRIMARY_TEXT,
            corner_radius=8,
            font=("Segoe UI", 11, "bold"),
        )
        btn_save.pack(pady=16)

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
        self.settings_mgr.update(
            theme=self.theme_opt.get(),
            default_wpm=int(self.wpm_slider.get()),
            punctuation_pause_ms=int(self.punct_slider.get()),
            paragraph_pause_ms=int(self.para_slider.get()),
            sound_notifications=bool(self.sound_switch.get()),
            start_minimized=bool(self.min_switch.get()),
            auto_save=bool(self.autosave_switch.get()),
        )
        messagebox.showinfo("Settings Saved", "Preferences saved to local configuration file.")

    # =========================================================================
    # Hotkeys Callbacks
    # =========================================================================

    def _register_hotkeys(self):
        s = self.settings_mgr.settings
        if s.global_hotkeys_enabled:
            success = self.hotkeys.start_listening(
                start_hk=s.hotkey_start,
                pause_hk=s.hotkey_pause,
                stop_hk=s.hotkey_stop,
                emergency_hk=s.hotkey_emergency,
            )
            if not success and self.hotkeys.last_registration_error:
                logger.warning("Hotkey warning: %s", self.hotkeys.last_registration_error)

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
        self._ui_queue.put(lambda: self.engine.stop(is_emergency=True))
        if threading.current_thread() is threading.main_thread():
            self._process_ui_queue()

    def _on_close(self):
        self._is_alive = False
        if hasattr(self, '_after_id') and self._after_id and self.root:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        # Save window size
        if self.settings_mgr.settings.remember_window_size and self.root:
            try:
                self.settings_mgr.update(
                    window_width=self.root.winfo_width(),
                    window_height=self.root.winfo_height(),
                )
            except Exception:
                pass
        self.hotkeys.stop_listening()
        self.engine.stop()
        if self.root:
            try:
                self.root.destroy()
            except Exception:
                pass

    def run(self):
        if self.root:
            self.root.mainloop()
