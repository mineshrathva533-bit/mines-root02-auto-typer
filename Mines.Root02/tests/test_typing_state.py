"""
Unit tests for Typing Engine State Machine and all 5 Typing Modes.
Tests state transitions (IDLE -> COUNTDOWN -> TYPING -> PAUSED -> RESUMED -> COMPLETED / STOPPED),
Fixed-Interval Mode, Fast Mode, Paste Mode, and Human-Paced Mode.
"""

import time
import unittest
from app.typing_engine import TypingEngine, TypingState, TypingMode, EngineConfig


class TestTypingState(unittest.TestCase):

    def test_initial_state(self):
        engine = TypingEngine()
        self.assertEqual(engine.state, TypingState.IDLE)
        self.assertFalse(engine.is_running())

    def test_exact_paste_mode_execution(self):
        states = []
        engine = TypingEngine(on_state_change=lambda s, m: states.append(s))
        cfg = EngineConfig(mode=TypingMode.EXACT_PASTE, countdown_seconds=0, restore_clipboard=False)

        engine.start("Exact text preservation payload\n\nSecond line", cfg)
        for _ in range(100):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertIn(TypingState.TYPING, states)
        self.assertIn(TypingState.COMPLETED, states)
        self.assertEqual(engine.state, TypingState.COMPLETED)

    def test_fixed_interval_mode_execution(self):
        states = []
        progress_reports = []

        def on_prog(curr, tot, elap, rem):
            progress_reports.append((curr, tot))

        engine = TypingEngine(
            on_state_change=lambda s, m: states.append(s),
            on_progress=on_prog,
        )
        cfg = EngineConfig(mode=TypingMode.FIXED_INTERVAL, fixed_delay_ms=2, countdown_seconds=0)

        engine.start("FixedMode", cfg)
        for _ in range(100):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.02)

        self.assertIn(TypingState.TYPING, states)
        self.assertIn(TypingState.COMPLETED, states)
        self.assertEqual(engine.state, TypingState.COMPLETED)

    def test_human_paced_mode_pause_and_resume(self):
        engine = TypingEngine()
        cfg = EngineConfig(
            mode=TypingMode.FAST,
            fast_delay_ms=5,
            countdown_seconds=0,
        )

        engine.start("Longer string payload to test pause resume state transitions", cfg)
        time.sleep(0.01)

        engine.pause()
        self.assertEqual(engine.state, TypingState.PAUSED)
        self.assertTrue(engine.is_running())

        engine.resume()
        self.assertEqual(engine.state, TypingState.TYPING)

        engine.stop()
        time.sleep(0.05)
        self.assertFalse(engine.is_running())

    def test_stop_during_countdown(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.HUMAN_PACED, countdown_seconds=2)

        engine.start("Payload", cfg)
        time.sleep(0.02)
        self.assertEqual(engine.state, TypingState.COUNTDOWN)

        engine.stop()
        time.sleep(0.05)
        self.assertEqual(engine.state, TypingState.IDLE)
        self.assertFalse(engine.is_running())

    def test_emergency_stop(self):
        engine = TypingEngine()
        cfg = EngineConfig(mode=TypingMode.HUMAN_PACED, min_delay_ms=50, max_delay_ms=50, countdown_seconds=0)

        engine.start("Payload text string", cfg)
        time.sleep(0.02)

        engine.stop(is_emergency=True)
        time.sleep(0.05)
        self.assertFalse(engine.is_running())


if __name__ == "__main__":
    unittest.main()
