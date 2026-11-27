"""
Automated Text Preservation Tests for mines.root02 Auto Typer.
Verifies exact character-by-character preservation of user input strings without
trimming, whitespace collapse, paragraph merging, or character modifications.
Directly tests the 10 mandatory test strings, CRLF, Gujarati text, and multiline formatting.
"""

import unittest
from app.editor import (
    preserve_exact_text,
    count_characters,
    count_words,
    count_lines,
    calculate_metrics,
)


class TestTextPreservation(unittest.TestCase):

    # -------------------------------------------------------------------------
    # Mandatory 10 Exact Preservation Tests
    # -------------------------------------------------------------------------

    def test_01_simple_words(self):
        original = "Hello World"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(len(preserved), len(original))
        self.assertEqual(count_characters(preserved), 11)
        self.assertEqual(count_words(preserved), 2)
        self.assertEqual(count_lines(preserved), 1)

    def test_02_two_paragraphs(self):
        original = "First paragraph\n\nSecond paragraph"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_characters(preserved), 33)
        self.assertEqual(count_lines(preserved), 3)

    def test_03_multiple_blank_lines(self):
        original = "First paragraph\n\n\nFourth line"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 4)

    def test_04_three_lines(self):
        original = "Line one\nLine two\nLine three"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 3)

    def test_05_leading_spaces_indented(self):
        original = "  Indented text"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertTrue(preserved.startswith("  "))
        self.assertEqual(count_characters(preserved), 15)

    def test_06_trailing_spaces(self):
        original = "Text with trailing spaces   "
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertTrue(preserved.endswith("   "))
        self.assertEqual(count_characters(preserved), 28)

    def test_07_tab_character(self):
        original = "First\tSecond"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertIn("\t", preserved)
        self.assertEqual(count_characters(preserved), 12)

    def test_08_multiple_paragraphs_varying_gaps(self):
        original = "One\n\nTwo\n\n\nThree"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 6)

    def test_09_punctuation_and_newline(self):
        original = "Hello,\n\nworld!"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 3)

    def test_10_gujarati_text(self):
        original = "ગુજરાતી લખાણ\n\nબીજો ફકરો"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 3)
        self.assertIn("ગુજરાતી", preserved)
        self.assertIn("બીજો", preserved)

    # -------------------------------------------------------------------------
    # Additional Preservation Tests: CRLF, Consecutive Spaces, Tabs, Unicode
    # -------------------------------------------------------------------------

    def test_crlf_windows_newlines(self):
        original = "Windows Line 1\r\nWindows Line 2\r\n\r\nWindows Line 4"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 4)

    def test_consecutive_spaces_preserved(self):
        original = "Item    with     multiple      spaces"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_characters(preserved), len(original))

    def test_leading_and_trailing_newlines(self):
        original = "\n\nLeading and trailing newlines\n\n"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 5)

    def test_empty_string(self):
        original = ""
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, "")
        self.assertEqual(count_characters(preserved), 0)
        self.assertEqual(count_words(preserved), 0)
        self.assertEqual(count_lines(preserved), 0)

    def test_long_text_block(self):
        chunk = "Sample paragraph with words, punctuation, and details.\n"
        original = chunk * 200
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)
        self.assertEqual(count_lines(preserved), 201)

    def test_unicode_and_symbols(self):
        original = "Symbols: ©, ®, ™, €, •, →, ★, ☕ | Math: ∑, √, π, ∞"
        preserved = preserve_exact_text(original)
        self.assertEqual(preserved, original)


if __name__ == "__main__":
    unittest.main()
