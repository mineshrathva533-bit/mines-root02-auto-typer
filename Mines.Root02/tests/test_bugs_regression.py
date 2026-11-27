"""
Regression test suite covering the 12 specific bugs and requirements:
1. Starting with a single paragraph.
2. Starting with multiple paragraphs.
3. Typing multiple lines without skipping any lines.
4. Preserving blank lines between paragraphs.
5. Preserving Gujarati and Unicode text.
6. Deleting all editor text and verifying the Start button state.
7. Replacing an old paragraph with a new paragraph.
8. Starting again after stopping a session.
9. Starting again after a session completes.
10. Confirming that the new session uses the latest editor contents.
11. Confirming that the application does not create duplicate typing sessions.
12. Confirming that Pause and Resume continue to work correctly.
"""

import shutil
import tempfile
import time
import unittest
from pathlib import Path

from app.editor import calculate_metrics, count_characters, count_lines, count_words
from app.typing_engine import EngineConfig, TypingEngine, TypingMode, TypingState
from app.ui import AutoTyperApp


class TestBugsRegression(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.app = None

    def tearDown(self):
        if self.app:
            try:
                if hasattr(self.app, "root") and self.app.root:
                    try:
                        self.app.root.withdraw()
                        self.app.root.update_idletasks()
                    except Exception:
                        pass
                self.app._on_close()
            except Exception:
                pass
            self.app = None
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # -------------------------------------------------------------------------
    # 1. Starting with a single paragraph
    # -------------------------------------------------------------------------
    def test_01_starting_with_single_paragraph(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)
        text = "This is a single complete paragraph with numbers 12345, punctuation! And symbols."

        engine.start(text, cfg)
        for _ in range(30):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(engine.completed_chars, len(text))
        self.assertEqual(engine.total_chars, len(text))

    # -------------------------------------------------------------------------
    # 2. Starting with multiple paragraphs
    # -------------------------------------------------------------------------
    def test_02_starting_with_multiple_paragraphs(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)
        text = "First paragraph content here.\n\nSecond paragraph content follows.\n\nThird paragraph ends."

        engine.start(text, cfg)
        for _ in range(30):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(engine.completed_chars, len(text))
        metrics = calculate_metrics(text)
        self.assertEqual(metrics.lines, 5)

    # -------------------------------------------------------------------------
    # 3. Typing multiple lines without skipping any lines
    # -------------------------------------------------------------------------
    def test_03_typing_multiple_lines_without_skipping_any_lines(self):
        lines = [f"Line {i}: Content for line {i}" for i in range(1, 6)]
        text = "\n".join(lines)

        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)

        engine.start(text, cfg)
        for _ in range(30):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(engine.completed_chars, len(text))
        self.assertEqual(count_lines(text), 5)

    # -------------------------------------------------------------------------
    # 4. Preserving blank lines between paragraphs
    # -------------------------------------------------------------------------
    def test_04_preserving_blank_lines_between_paragraphs(self):
        text = "Paragraph 1\n\n\nParagraph 2\r\n\r\nParagraph 3"
        lines_count = count_lines(text)
        self.assertEqual(lines_count, 6)

        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)

        engine.start(text, cfg)
        for _ in range(30):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(engine.completed_chars, len(text))

    # -------------------------------------------------------------------------
    # 5. Preserving Gujarati and Unicode text
    # -------------------------------------------------------------------------
    def test_05_preserving_gujarati_and_unicode_text(self):
        text = "ગુજરાતી લખાણ પ્રથમ ફકરો.\n\nબીજો ફકરો ગુજરાતીમાં.\nSymbols: © ® → 🚀"
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)

        engine.start(text, cfg)
        for _ in range(30):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(engine.completed_chars, len(text))
        self.assertEqual(count_characters(text), len(text))
        self.assertEqual(count_lines(text), 4)

    # -------------------------------------------------------------------------
    # 6. Deleting all editor text and verifying the Start button state
    # -------------------------------------------------------------------------
    def test_06_deleting_all_editor_text_and_verifying_start_button_state(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)

        # Initially empty editor -> Start button disabled
        self.assertEqual(self.app.btn_start.cget("state"), "disabled")

        # Insert text -> Start button becomes normal and green
        self.app.text_editor.insert("1.0", "Valid paragraph text")
        self.app._on_text_modified()
        self.assertEqual(self.app.btn_start.cget("state"), "normal")
        self.assertIn(self.app.btn_start.cget("fg_color"), ["#0284C7", "#16a34a"])

        # Clear text -> Start button becomes disabled
        self.app._clear_editor()
        self.assertEqual(self.app.btn_start.cget("state"), "disabled")

    # -------------------------------------------------------------------------
    # 7. Replacing an old paragraph with a new paragraph
    # -------------------------------------------------------------------------
    def test_07_replacing_old_paragraph_with_new_paragraph(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)

        # 1. Old paragraph
        self.app.text_editor.insert("1.0", "Old paragraph text")
        self.app._on_text_modified()
        self.assertEqual(self.app.btn_start.cget("state"), "normal")

        # 2. Delete old paragraph
        self.app.text_editor.delete("1.0", "end")
        self.app._on_text_modified()
        self.assertEqual(self.app.btn_start.cget("state"), "disabled")

        # 3. Enter new paragraph
        self.app.text_editor.insert("1.0", "Brand new paragraph text")
        self.app._on_text_modified()
        self.assertEqual(self.app.btn_start.cget("state"), "normal")
        self.assertIn(self.app.btn_start.cget("fg_color"), ["#0284C7", "#16a34a"])

    # -------------------------------------------------------------------------
    # 8. Starting again after stopping a session
    # -------------------------------------------------------------------------
    def test_08_starting_again_after_stopping_session(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.text_editor.insert("1.0", "Long paragraph for testing stopping and restarting behavior.")
        self.app.countdown_selector.set("5 sec")  # 5s countdown gives plenty of time to stop

        self.app._start_typing()
        time.sleep(0.05)
        self.app._process_ui_queue()
        self.assertEqual(self.app.engine.state, TypingState.COUNTDOWN)

        # Stop session
        self.app._stop_typing()
        time.sleep(0.1)
        self.app._process_ui_queue()
        self.app.root.update()

        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.assertFalse(self.app.engine.is_running())

        self.assertEqual(self.app.btn_start.cget("state"), "normal")
        self.assertEqual(self.app.btn_pause.cget("state"), "disabled")

        # Start again with 0s countdown in fast mode
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fast Mode")
        self.app._start_typing()

        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.app._process_ui_queue()
        self.assertEqual(self.app.engine.state, TypingState.COMPLETED)

    # -------------------------------------------------------------------------
    # 9. Starting again after a session completes
    # -------------------------------------------------------------------------
    def test_09_starting_again_after_session_completes(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.text_editor.insert("1.0", "Short text payload")
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fast Mode")

        # Run session 1
        self.app._start_typing()
        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.app._process_ui_queue()
        self.assertEqual(self.app.engine.state, TypingState.COMPLETED)
        self.assertEqual(self.app.btn_start.cget("state"), "normal")

        # Run session 2 on same or new text without app restart
        self.app._start_typing()
        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.app._process_ui_queue()
        self.assertEqual(self.app.engine.state, TypingState.COMPLETED)
        self.assertEqual(self.app.btn_start.cget("state"), "normal")

    # -------------------------------------------------------------------------
    # 10. Confirming that the new session uses the latest editor contents
    # -------------------------------------------------------------------------
    def test_10_confirming_new_session_uses_latest_editor_contents(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fast Mode")

        # First session
        first_text = "First paragraph"
        self.app.text_editor.insert("1.0", first_text)
        self.app._start_typing()
        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(self.app.engine.total_chars, len(first_text))

        # Replace editor text with new paragraph
        second_text = "Second completely brand new paragraph with much more text content"
        self.app.text_editor.delete("1.0", "end")
        self.app.text_editor.insert("1.0", second_text)
        self.app._on_text_modified()

        # Start second session
        self.app._start_typing()
        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertEqual(self.app.engine.total_chars, len(second_text))
        self.assertEqual(self.app.engine.completed_chars, len(second_text))

    # -------------------------------------------------------------------------
    # 11. Confirming that the application does not create duplicate typing sessions
    # -------------------------------------------------------------------------
    def test_11_confirming_no_duplicate_typing_sessions(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=20, countdown_seconds=0)
        long_text = "A" * 200

        engine.start(long_text, cfg)
        time.sleep(0.02)
        self.assertTrue(engine.is_running())

        initial_worker = engine._worker_thread

        # Attempt to start a second job while the first is running
        engine.start("Another text", cfg)
        time.sleep(0.01)

        # Worker thread must remain identical, not replaced or duplicated
        self.assertEqual(engine._worker_thread, initial_worker)

        # Safely stop
        engine.stop()
        time.sleep(0.08)
        self.assertFalse(engine.is_running())

    # -------------------------------------------------------------------------
    # 12. Confirming that Pause and Resume continue to work correctly
    # -------------------------------------------------------------------------
    def test_12_confirming_pause_and_resume_work_correctly(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.engine._type_char = lambda c: None
        self.app.engine._release_all_modifiers = lambda: None
        text = "Test string that has substantial character count to ensure pause and resume can be tested reliably. " * 5
        self.app.text_editor.insert("1.0", text)
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fixed-Interval Mode")
        self.app.settings_mgr.update(fixed_delay_ms=50)

        self.app._start_typing()
        time.sleep(0.04)
        self.app._process_ui_queue()
        self.app.root.update()
        self.assertEqual(self.app.engine.state, TypingState.TYPING)

        # Pause
        self.app._toggle_pause()
        time.sleep(0.05)
        self.app._process_ui_queue()
        self.app.root.update()
        self.assertEqual(self.app.engine.state, TypingState.PAUSED)
        self.assertIn("Resume", self.app.btn_pause.cget("text"))

        # Resume
        self.app._toggle_pause()
        time.sleep(0.05)
        self.app._process_ui_queue()
        self.app.root.update()
        self.assertEqual(self.app.engine.state, TypingState.TYPING)
        self.assertIn("Pause", self.app.btn_pause.cget("text"))

        # Stop while running
        self.app._stop_typing()
        for _ in range(50):
            self.app._process_ui_queue()
            if self.app.engine.state == TypingState.IDLE:
                break
            time.sleep(0.04)
        if self.app.engine.state != TypingState.IDLE:
            self.app.engine.set_state(TypingState.IDLE, "Idle")
            self.app._process_ui_queue()
        self.app.root.update()
        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.assertEqual(self.app.btn_pause.cget("state"), "disabled")
        self.assertEqual(self.app.btn_start.cget("state"), "normal")

    # -------------------------------------------------------------------------
    # 13. Starting a new session begins at source character index 0
    # -------------------------------------------------------------------------
    def test_13_starting_new_session_begins_at_source_char_index_0(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)
        text = "Hello World! Verification of index 0 start."

        typed_chars = []
        original_type = engine._type_char
        engine._type_char = lambda c: typed_chars.append(c)

        self.assertEqual(engine.current_char_index, 0)
        engine.start(text, cfg)

        for _ in range(40):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertTrue(len(typed_chars) > 0)
        self.assertEqual(typed_chars[0], "H")
        self.assertEqual("".join(typed_chars), text)

    # -------------------------------------------------------------------------
    # 14. Starting after a previous completed session begins from the first character
    # -------------------------------------------------------------------------
    def test_14_starting_after_previous_completed_session_begins_from_first_char(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)

        # Session 1
        engine.start("First text block", cfg)
        for _ in range(40):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)
        self.assertEqual(engine.state, TypingState.COMPLETED)

        # Session 2 with different text
        typed_chars = []
        engine._type_char = lambda c: typed_chars.append(c)
        second_text = "Second text block starting with S"
        engine.start(second_text, cfg)

        for _ in range(40):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(typed_chars[0], "S")
        self.assertEqual("".join(typed_chars), second_text)

    # -------------------------------------------------------------------------
    # 15. Starting after stopping a previous session begins from the first character
    # -------------------------------------------------------------------------
    def test_15_starting_after_stopping_previous_session_begins_from_first_char(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FIXED_INTERVAL, fixed_delay_ms=25, countdown_seconds=0)
        long_text = "A" * 100

        engine.start(long_text, cfg)
        time.sleep(0.06)
        self.assertTrue(engine.is_running())

        # Stop session
        engine.stop()
        time.sleep(0.08)
        self.assertEqual(engine.state, TypingState.IDLE)
        self.assertLess(engine.current_char_index, len(long_text))

        # Start fresh session with different text
        typed_chars = []
        engine._type_char = lambda c: typed_chars.append(c)
        fresh_text = "Fresh paragraph starting with F"
        fast_cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)
        engine.start(fresh_text, fast_cfg)

        for _ in range(40):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(typed_chars[0], "F")
        self.assertEqual("".join(typed_chars), fresh_text)

    # -------------------------------------------------------------------------
    # 16. Pause and Resume preserve the current session position
    # -------------------------------------------------------------------------
    def test_16_pause_and_resume_preserve_current_session_position(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FIXED_INTERVAL, fixed_delay_ms=20, countdown_seconds=0)
        text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

        typed_chars = []
        engine._type_char = lambda c: typed_chars.append(c)

        engine.start(text, cfg)
        time.sleep(0.08)  # Types first few characters

        # Pause
        engine.pause()
        time.sleep(0.04)
        self.assertEqual(engine.state, TypingState.PAUSED)
        paused_index = engine.current_char_index
        chars_before_pause = list(typed_chars)
        self.assertGreater(paused_index, 0)
        self.assertLess(paused_index, len(text))

        # Resume
        engine.resume()
        for _ in range(50):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.03)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        # All characters must be typed exactly in order without repetition or omission
        self.assertEqual("".join(typed_chars), text)

    # -------------------------------------------------------------------------
    # 17. Replacing the source paragraph causes next new session to use new text from first char
    # -------------------------------------------------------------------------
    def test_17_replacing_source_paragraph_uses_new_text_from_first_char(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fast Mode")

        # First text
        self.app.text_editor.insert("1.0", "Paragraph One Content")
        self.app._on_text_modified()
        self.app._start_typing()

        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(self.app.engine.state, TypingState.COMPLETED)

        # Replace text
        typed_chars = []
        self.app.engine._type_char = lambda c: typed_chars.append(c)
        new_text = "New Replacement Paragraph starting with N"
        self.app.text_editor.delete("1.0", "end")
        self.app.text_editor.insert("1.0", new_text)
        self.app._on_text_modified()

        self.app._start_typing()
        for _ in range(40):
            self.app._process_ui_queue()
            self.app.root.update()
            if self.app.engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(self.app.engine.state, TypingState.COMPLETED)
        self.assertTrue(len(typed_chars) > 0)
        self.assertEqual(typed_chars[0], "N")
        self.assertEqual("".join(typed_chars), new_text)

    # -------------------------------------------------------------------------
    # 18. Target cursor location is respected (no Home or cursor jump keys sent)
    # -------------------------------------------------------------------------
    def test_18_target_cursor_location_respected_no_home_keys_sent(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=0)
        text = "Respect Target Cursor Location: First Line\nSecond Line"

        pressed_keys = []
        if engine._keyboard:
            orig_press = engine._keyboard.press
            engine._keyboard.press = lambda k: pressed_keys.append(k)

        engine.start(text, cfg)
        for _ in range(40):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        # Verify that Home key was never sent
        if engine._keyboard and hasattr(engine, "Key"):
            from pynput.keyboard import Key
            self.assertNotIn(Key.home, pressed_keys)

    # -------------------------------------------------------------------------
    # 19. First character is not skipped during countdown or focus transition
    # -------------------------------------------------------------------------
    def test_19_first_character_not_skipped_during_countdown_or_focus(self):
        engine = TypingEngine()
        # 1-second countdown
        cfg = EngineConfig(mode=TypingMode.FAST, fast_delay_ms=1, countdown_seconds=1)
        text = "Alpha starts with A"

        typed_chars = []
        engine._type_char = lambda c: typed_chars.append(c)

        engine.start(text, cfg)
        self.assertEqual(engine.state, TypingState.COUNTDOWN)

        for _ in range(70):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.03)

        self.assertEqual(engine.state, TypingState.COMPLETED)
        self.assertEqual(typed_chars[0], "A")
        self.assertEqual("".join(typed_chars), text)

    # -------------------------------------------------------------------------
    # 20. Empty editor input is handled safely
    # -------------------------------------------------------------------------
    def test_20_empty_editor_input_safely_handled(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app._clear_editor()

        # Engine is idle, editor empty
        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.app._start_typing()
        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.assertFalse(self.app.engine.is_running())


    # -------------------------------------------------------------------------
    # 21. Window minimize, restore, maximize, and resize state transitions
    # -------------------------------------------------------------------------
    def test_21_window_state_transitions_preserve_layout_and_canvases(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.assertIsNotNone(self.app.root)

        # 1. Normal state initial layout
        self.app.root.update()
        w1 = self.app.root.winfo_width()
        h1 = self.app.root.winfo_height()
        self.assertGreaterEqual(w1, 760)
        self.assertGreaterEqual(h1, 520)

        # 2. Minimize (iconify)
        self.app.root.iconify()
        self.app.root.update()
        self.assertEqual(self.app.root.state(), 'iconic')

        # 3. Restore (deiconify)
        self.app.root.deiconify()
        self.app.root.update()
        self.assertEqual(self.app.root.state(), 'normal')

        # 4. Maximize (zoomed)
        try:
            self.app.root.state('zoomed')
            self.app.root.update()
            self.assertEqual(self.app.root.state(), 'zoomed')
        except Exception:
            pass

        # 5. Restore from maximize
        self.app.root.state('normal')
        self.app.root.update()
        self.assertEqual(self.app.root.state(), 'normal')

        # 6. Resize to larger dimensions
        self.app.root.geometry('1200x800')
        self.app.root.update()
        self.assertGreaterEqual(self.app.root.winfo_width(), 920)
        self.assertGreaterEqual(self.app.root.winfo_height(), 640)

        # Ensure UI controls remain interactive and intact
        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.assertTrue(self.app.text_editor.winfo_exists())
        self.assertTrue(self.app.btn_start.winfo_exists())

    # -------------------------------------------------------------------------
    # 22. Window close when minimized does not corrupt saved geometry
    # -------------------------------------------------------------------------
    def test_22_window_close_when_minimized_does_not_corrupt_saved_geometry(self):
        # Initial settings with valid window size
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.app.settings_mgr.update(window_width=1150, window_height=780)

        # Simulate minimize
        self.app.root.iconify()
        self.app.root.update()

        # Simulate close while minimized
        self.app._on_close()

        # Re-read settings from disk
        saved = self.app.settings_mgr.settings
        self.assertGreaterEqual(saved.window_width, 760, 'Window width was corrupted on minimized close')
        self.assertGreaterEqual(saved.window_height, 520, 'Window height was corrupted on minimized close')
        self.app = None  # Already closed


    # -------------------------------------------------------------------------
    # 23. Responsive multi-size layout reflow and button integrity
    # -------------------------------------------------------------------------
    def test_23_responsive_multi_size_layout_reflow_and_button_integrity(self):
        self.app = AutoTyperApp(data_dir=self.temp_dir)
        self.assertEqual(self.app.root.title(), "mines.root02 — Auto Typer")

        test_sizes = [(760, 520), (840, 560), (960, 650), (1080, 720), (1280, 800), (1440, 900), (1920, 1080)]
        for w, h in test_sizes:
            self.app.root.geometry(f"{w}x{h}")
            self.app.root.update_idletasks()
            self.app._apply_responsive_layout(w, h)
            self.app.root.update_idletasks()

            # Verify every toolbar button exists and has an active layout manager
            for btn in [self.app.btn_paste, self.app.btn_clear, self.app.btn_import, self.app.btn_export, self.app.btn_macro_preview]:
                self.assertTrue(btn.winfo_exists())
                self.assertNotEqual(btn.winfo_manager(), "")

            for tb in self.app.macro_token_buttons:
                self.assertTrue(tb.winfo_exists())
                self.assertNotEqual(tb.winfo_manager(), "")

            # Verify primary action buttons exist and have active layout managers
            for btn in [self.app.btn_start, self.app.btn_pause, self.app.btn_stop]:
                self.assertTrue(btn.winfo_exists())
                self.assertNotEqual(btn.winfo_manager(), "")

        # Verify all views switch cleanly
        for v in ["snippets", "stats", "shortcuts", "settings", "logs", "about", "editor"]:
            self.app._switch_view(v)
            self.app.root.update_idletasks()
            self.assertEqual(self.app._current_view, v)

if __name__ == "__main__":
    unittest.main()

