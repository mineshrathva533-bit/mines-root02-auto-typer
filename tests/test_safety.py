"""
Unit tests for Safety and Security validation.
Verifies empty text rejection, mode validation, countdown safety checks,
and Windows standard-user security guidance.
"""

import unittest
from app.safety import validate_typing_request, explain_windows_uipi_limitation


class TestSafety(unittest.TestCase):

    def test_empty_text_rejected(self):
        res = validate_typing_request("", "human", 3)
        self.assertFalse(res.is_valid)
        self.assertIn("empty", res.error_message.lower())

        res2 = validate_typing_request("   \n\t  ", "human", 3)
        self.assertFalse(res2.is_valid)

    def test_valid_input_passes(self):
        res = validate_typing_request("Valid typing text payload", "human", 3)
        self.assertTrue(res.is_valid)
        self.assertIsNone(res.error_message)

    def test_invalid_mode_rejected(self):
        res = validate_typing_request("Hello", "unsupported_mode", 3)
        self.assertFalse(res.is_valid)
        self.assertIn("Invalid typing mode", res.error_message)

    def test_negative_countdown_rejected(self):
        res = validate_typing_request("Hello", "human", -1)
        self.assertFalse(res.is_valid)
        self.assertIn("negative", res.error_message.lower())

    def test_uipi_explanation_content(self):
        text = explain_windows_uipi_limitation()
        self.assertIn("UIPI", text)
        self.assertIn("Administrator", text)
        self.assertIn("standard", text.lower())


if __name__ == "__main__":
    unittest.main()
