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
        self.assertEqual(self.app.btn_start.cget("fg_color"), "#16a34a")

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
        self.assertEqual(self.app.btn_start.cget("fg_color"), "#16a34a")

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
        text = "Test string that has substantial character count to ensure pause and resume can be tested reliably."
        self.app.text_editor.insert("1.0", text)
        self.app.countdown_selector.set("0 sec")
        self.app.mode_selector.set("Fixed-Interval Mode")
        self.app.settings_mgr.update(fixed_delay_ms=20)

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
        time.sleep(0.1)
        self.app._process_ui_queue()
        self.app.root.update()
        self.assertEqual(self.app.engine.state, TypingState.IDLE)
        self.assertEqual(self.app.btn_pause.cget("state"), "disabled")
        self.assertEqual(self.app.btn_start.cget("state"), "normal")


if __name__ == "__main__":
    unittest.main()
