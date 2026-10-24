"""
Unit tests for Typing Engine.
Tests state machine transitions, pause/resume signaling, stop signaling,
and callback dispatching in a controlled headless environment.
"""

import time
import unittest
from app.typing_engine import TypingEngine, TypingState, TypingMode, EngineConfig


class TestTypingEngine(unittest.TestCase):

    def test_initial_state(self):
        engine = TypingEngine()
        self.assertEqual(engine.state, TypingState.IDLE)
        self.assertFalse(engine.is_running())

    def test_countdown_and_completion(self):
        states_recorded = []

        def on_state(state, msg):
            states_recorded.append(state)

        engine = TypingEngine(on_state_change=on_state)
        # Configure fast test job
        cfg = EngineConfig(
            mode=TypingMode.FAST,
            fast_delay_ms=1,
            countdown_seconds=0,
        )

        engine.start("Test", cfg)
        for _ in range(20):
            if engine.state == TypingState.COMPLETED:
                break
            time.sleep(0.05)

        self.assertIn(TypingState.TYPING, states_recorded)
        self.assertIn(TypingState.COMPLETED, states_recorded)
        self.assertEqual(engine.state, TypingState.COMPLETED)

    def test_pause_and_resume(self):
        engine = TypingEngine()
        cfg = EngineConfig(
            mode=TypingMode.FAST,
            fast_delay_ms=5,
            countdown_seconds=0,
        )

        engine.start("Long text block for testing pause and resume behavior that has enough length", cfg)
        time.sleep(0.01)
        self.assertIn(engine.state, (TypingState.TYPING, TypingState.PAUSED, TypingState.COMPLETED))

        engine.pause()
        self.assertEqual(engine.state, TypingState.PAUSED)
        self.assertTrue(engine.is_running())

        engine.resume()
        self.assertEqual(engine.state, TypingState.TYPING)

        engine.stop()
        time.sleep(0.05)
        self.assertFalse(engine.is_running())

    def test_stop_signal(self):
        engine = TypingEngine()
        cfg = EngineConfig(
            mode=TypingMode.HUMAN_LIKE,
            min_delay_ms=50,
            max_delay_ms=50,
            countdown_seconds=1,
        )

        engine.start("Text that should be stopped during countdown", cfg)
        time.sleep(0.02)
        self.assertEqual(engine.state, TypingState.COUNTDOWN)

        engine.stop()
        time.sleep(0.05)
        self.assertEqual(engine.state, TypingState.IDLE)
        self.assertFalse(engine.is_running())


if __name__ == "__main__":
    unittest.main()
