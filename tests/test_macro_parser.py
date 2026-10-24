"""
Unit tests for Macro Parser.
Verifies parsing of {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY <ms>},
error detection on malformed or negative delays, and preview output.
"""

import unittest
from app.macro_parser import (
    parse_macro,
    generate_macro_preview,
    MacroAction,
    ActionType,
    MacroParseError,
)


class TestMacroParser(unittest.TestCase):

    def test_empty_string(self):
        actions = parse_macro("")
        self.assertEqual(len(actions), 0)

    def test_plain_text_without_tokens(self):
        actions = parse_macro("Hello, world!")
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].action_type, ActionType.TEXT)
        self.assertEqual(actions[0].value, "Hello, world!")

    def test_standard_tokens(self):
        macro = "Hello{ENTER}{TAB}World{SPACE}!{BACKSPACE}"
        actions = parse_macro(macro)

        types = [a.action_type for a in actions]
        self.assertEqual(types, [
            ActionType.TEXT,
            ActionType.KEY_ENTER,
            ActionType.KEY_TAB,
            ActionType.TEXT,
            ActionType.KEY_SPACE,
            ActionType.TEXT,
            ActionType.KEY_BACKSPACE,
        ])
        self.assertEqual(actions[0].value, "Hello")
        self.assertEqual(actions[3].value, "World")
        self.assertEqual(actions[5].value, "!")

    def test_valid_delay_token(self):
        macro = "Text1{DELAY 500}Text2{DELAY 1200}"
        actions = parse_macro(macro)
        self.assertEqual(len(actions), 4)
        self.assertEqual(actions[1].action_type, ActionType.DELAY)
        self.assertEqual(actions[1].delay_ms, 500)
        self.assertEqual(actions[3].action_type, ActionType.DELAY)
        self.assertEqual(actions[3].delay_ms, 1200)

    def test_case_insensitivity(self):
        macro = "{enter}{Tab}{space}{backspace}{delay 300}"
        actions = parse_macro(macro)
        self.assertEqual(len(actions), 5)
        self.assertEqual(actions[0].action_type, ActionType.KEY_ENTER)
        self.assertEqual(actions[1].action_type, ActionType.KEY_TAB)
        self.assertEqual(actions[2].action_type, ActionType.KEY_SPACE)
        self.assertEqual(actions[3].action_type, ActionType.KEY_BACKSPACE)
        self.assertEqual(actions[4].action_type, ActionType.DELAY)
        self.assertEqual(actions[4].delay_ms, 300)

    def test_invalid_token_raises_error(self):
        with self.assertRaises(MacroParseError) as ctx:
            parse_macro("Hello {UNSUPPORTED_TOKEN} World")
        self.assertIn("Unknown macro token", str(ctx.exception))

    def test_negative_delay_raises_error(self):
        with self.assertRaises(MacroParseError) as ctx:
            parse_macro("Hello {DELAY -100} World")
        self.assertIn("Negative delay", str(ctx.exception))

    def test_non_integer_delay_raises_error(self):
        with self.assertRaises(MacroParseError) as ctx:
            parse_macro("Hello {DELAY abc} World")
        self.assertIn("Invalid delay value", str(ctx.exception))

    def test_excessive_delay_threshold(self):
        with self.assertRaises(MacroParseError) as ctx:
            parse_macro("Hello {DELAY 999999999} World")
        self.assertIn("exceeds maximum safety threshold", str(ctx.exception))

    def test_macro_preview(self):
        preview = generate_macro_preview("User{TAB}{ENTER}")
        self.assertEqual(len(preview), 3)
        self.assertIn("Type text", preview[0])
        self.assertIn("Tab", preview[1])
        self.assertIn("Enter", preview[2])


if __name__ == "__main__":
    unittest.main()
