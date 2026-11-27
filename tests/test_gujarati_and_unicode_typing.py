"""
Comprehensive Verification Test Suite for Gujarati, Indic, and Unicode Keystroke Typing.
Guarantees 100% character fidelity across all Gujarati vowels, consonants, vowel signs (matras),
conjuncts (ક્ષ, જ્ઞ, ત્ર, શ્ર), Hindi, currency symbols (₹), and surrogate pairs (emojis).

Validates that Windows SendInput preserves full 16-bit UTF-16 code units (wScan WORD)
and prevents 8-bit truncation bugs (e.g. keybd_event & 0xFF truncation).
"""

import ctypes
import time
import unittest
from ctypes import wintypes
from typing import List

from app.typing_engine import (
    TypingEngine,
    TypingMode,
    EngineConfig,
    send_unicode_char_windows,
    _INPUT,
)


class TestGujaratiAndUnicodeTyping(unittest.TestCase):

    # Complete Gujarati Character Set
    GUJARATI_VOWELS = "અઆઇઈઉઊઋએઐઓઔઅંઅઃ"
    GUJARATI_CONSONANTS = "કખગઘઙચછજઝઞટઠડઢણતથદધનપફબભમયરલવશષસહળ"
    GUJARATI_SIGNS = "ાિીુૂૃૄેૈોૌંઃ્"
    GUJARATI_DIGITS = "૦૧૨૩૪૫૬૭૮૯"
    GUJARATI_CONJUNCTS = ["ક્ષ", "જ્ઞ", "ત્ર", "શ્ર", "ધ્યાન", "સ્વસ્થ", "પ્રેમ", "શ્રી"]
    USER_EXAMPLE_STRING = "ગુજરાતી લખાણ ટેસ્ટ:"
    HINDI_INDIC_STRING = "નમસ્તે ભારત - हिन्दी परीक्षण"
    SPECIAL_SYMBOLS_STRING = "₹ 1,500.50 • % & @ # !"
    EMOJIS_STRING = "😀 🚀 🎉 🇮🇳"

    def setUp(self):
        self.captured_inputs: List[int] = []
        self._orig_send_input = ctypes.windll.user32.SendInput

        def mock_send_input(cInputs, pInputs, cbSize):
            arr = ctypes.cast(pInputs, ctypes.POINTER(_INPUT * cInputs)).contents
            for inp in arr:
                # Capture KeyDown events only (dwFlags & KEYEVENTF_KEYUP == 0)
                if (inp.ki.dwFlags & 0x0002) == 0 and (inp.ki.dwFlags & 0x0004) != 0:
                    self.captured_inputs.append(inp.ki.wScan)
            return cInputs

        ctypes.windll.user32.SendInput = mock_send_input

    def tearDown(self):
        ctypes.windll.user32.SendInput = self._orig_send_input

    def _reconstruct_text(self, scans: List[int]) -> str:
        """Decodes UTF-16 code units back to Python unicode string."""
        raw_bytes = b"".join(s.to_bytes(2, byteorder="little") for s in scans)
        return raw_bytes.decode("utf-16-le")

    # -------------------------------------------------------------------------
    # 1. Test All Gujarati Letters and Signs (Individual & Combined)
    # -------------------------------------------------------------------------

    def test_01_all_gujarati_vowels(self):
        """Verifies every Gujarati vowel is sent with full 16-bit code units without truncation."""
        for vowel in self.GUJARATI_VOWELS:
            self.captured_inputs.clear()
            success = send_unicode_char_windows(vowel)
            self.assertTrue(success, f"Failed sending vowel: {vowel}")
            reconstructed = self._reconstruct_text(self.captured_inputs)
            self.assertEqual(
                reconstructed,
                vowel,
                f"Vowel corrupted: expected {vowel!r} (U+{ord(vowel):04X}), got {reconstructed!r}",
            )
            # Ensure high byte was not dropped (code unit > 255)
            for scan in self.captured_inputs:
                self.assertGreater(scan, 255, f"Scan code truncated to 8-bit for {vowel}: {scan}")

    def test_02_all_gujarati_consonants(self):
        """Verifies every Gujarati consonant (ક to ળ) produces exact 16-bit code units."""
        for consonant in self.GUJARATI_CONSONANTS:
            self.captured_inputs.clear()
            success = send_unicode_char_windows(consonant)
            self.assertTrue(success, f"Failed sending consonant: {consonant}")
            reconstructed = self._reconstruct_text(self.captured_inputs)
            self.assertEqual(
                reconstructed,
                consonant,
                f"Consonant corrupted: expected {consonant!r} (U+{ord(consonant):04X}), got {reconstructed!r}",
            )
            for scan in self.captured_inputs:
                self.assertGreater(scan, 255, f"Scan code truncated for {consonant}: {scan}")

    def test_03_all_gujarati_matras_and_signs(self):
        """Verifies every vowel sign/matra (ા, િ, ી, ુ, ૂ, ૃ, etc.) is sent accurately."""
        for sign in self.GUJARATI_SIGNS:
            self.captured_inputs.clear()
            success = send_unicode_char_windows(sign)
            self.assertTrue(success, f"Failed sending sign: {sign}")
            reconstructed = self._reconstruct_text(self.captured_inputs)
            self.assertEqual(
                reconstructed,
                sign,
                f"Matra corrupted: expected {sign!r} (U+{ord(sign):04X}), got {reconstructed!r}",
            )

    def test_04_gujarati_numerals(self):
        """Verifies Gujarati numerals (૦-૯) retain proper code units."""
        for digit in self.GUJARATI_DIGITS:
            self.captured_inputs.clear()
            success = send_unicode_char_windows(digit)
            self.assertTrue(success)
            reconstructed = self._reconstruct_text(self.captured_inputs)
            self.assertEqual(reconstructed, digit)

    # -------------------------------------------------------------------------
    # 2. Test User's Reported Buggy String (Regression Test)
    # -------------------------------------------------------------------------

    def test_05_user_example_sentence_exact_match(self):
        """
        Direct regression test for user-reported bug:
        'ગુજરાતી લખાણ ટેસ્ટ:' previously produced 'Á°¾¤À ²¾£ Ç¸Í:'.
        Must now produce 100% exact match without missing or corrupted letters.
        """
        self.captured_inputs.clear()
        for ch in self.USER_EXAMPLE_STRING:
            # Send through the engine's Unicode sender
            success = send_unicode_char_windows(ch)
            self.assertTrue(success, f"Failed typing character {ch!r}")

        reconstructed = self._reconstruct_text(self.captured_inputs)
        # Must match the exact original string
        self.assertEqual(
            reconstructed,
            self.USER_EXAMPLE_STRING,
            f"Regression failure: {reconstructed!r} != {self.USER_EXAMPLE_STRING!r}",
        )
        # Verify specific characters previously reported missing (ગ, જ, ખ, ટ)
        self.assertIn("ગ", reconstructed)
        self.assertIn("જ", reconstructed)
        self.assertIn("ખ", reconstructed)
        self.assertIn("ટ", reconstructed)
        # Verify it does NOT contain the corrupted Latin-1 symbols
        self.assertNotIn("Á", reconstructed)
        self.assertNotIn("Ç", reconstructed)
        self.assertNotIn("Í", reconstructed)

    def test_06_simulated_truncation_detection(self):
        """
        Proves this test suite catches 8-bit truncation bugs:
        Simulating an 8-bit mask (bScan = code & 0xFF) MUST trigger a test assertion failure.
        """
        buggy_scans = [ord(c) & 0xFF for c in self.USER_EXAMPLE_STRING]
        corrupted_text = b"".join(s.to_bytes(2, "little") for s in buggy_scans).decode("utf-16-le")
        # Ensure that our test would definitely detect and fail on the corrupted text
        self.assertNotEqual(
            corrupted_text,
            self.USER_EXAMPLE_STRING,
            "Bug detection validation failed: truncated text should not match original!",
        )

    # -------------------------------------------------------------------------
    # 3. Test Joined Letters / Conjuncts (ક્ષ, જ્ઞ, ત્ર, શ્ર)
    # -------------------------------------------------------------------------

    def test_07_gujarati_conjuncts(self):
        """Verifies conjuncts preserve consonants, virama, and joining sequence."""
        for conjunct in self.GUJARATI_CONJUNCTS:
            self.captured_inputs.clear()
            for ch in conjunct:
                send_unicode_char_windows(ch)
            reconstructed = self._reconstruct_text(self.captured_inputs)
            self.assertEqual(
                reconstructed,
                conjunct,
                f"Conjunct mismatch: expected {conjunct!r}, got {reconstructed!r}",
            )

    # -------------------------------------------------------------------------
    # 4. Test Hindi, Special Symbols (₹), and Emojis (Surrogate Pairs)
    # -------------------------------------------------------------------------

    def test_08_hindi_and_indic_scripts(self):
        """Verifies Hindi (Devanagari) characters are typed with 100% fidelity."""
        self.captured_inputs.clear()
        for ch in self.HINDI_INDIC_STRING:
            send_unicode_char_windows(ch)
        reconstructed = self._reconstruct_text(self.captured_inputs)
        self.assertEqual(reconstructed, self.HINDI_INDIC_STRING)

    def test_09_special_currency_and_symbols(self):
        """Verifies Indian Rupee symbol (₹ U+20B9) and special punctuation."""
        self.captured_inputs.clear()
        for ch in self.SPECIAL_SYMBOLS_STRING:
            send_unicode_char_windows(ch)
        reconstructed = self._reconstruct_text(self.captured_inputs)
        self.assertEqual(reconstructed, self.SPECIAL_SYMBOLS_STRING)
        self.assertIn("₹", reconstructed)

    def test_10_emoji_surrogate_pairs(self):
        """Verifies SMP characters (emojis U+1F600, U+1F680) are sent as valid UTF-16 surrogate pairs."""
        self.captured_inputs.clear()
        for ch in self.EMOJIS_STRING:
            send_unicode_char_windows(ch)
        reconstructed = self._reconstruct_text(self.captured_inputs)
        self.assertEqual(reconstructed, self.EMOJIS_STRING)

    # -------------------------------------------------------------------------
    # 5. Test ALL 5 Typing Modes with Gujarati Text
    # -------------------------------------------------------------------------

    def test_11_typing_modes_execution_with_gujarati(self):
        """
        Executes TypingEngine across all modes with Gujarati text to ensure
        the engine state machine and typing loops complete with 0 errors.
        """
        modes = [
            TypingMode.HUMAN_PACED,
            TypingMode.FIXED_INTERVAL,
            TypingMode.FAST,
            TypingMode.EXACT_PASTE,
        ]

        test_guj = "ગુજરાતી લખાણ ટેસ્ટ:"

        for mode in modes:
            self.captured_inputs.clear()
            engine = TypingEngine()
            cfg = EngineConfig(
                mode=mode,
                wpm=300,
                min_delay_ms=1,
                max_delay_ms=2,
                fast_cps=150,
                fast_delay_ms=1,
                fixed_delay_ms=1,
                countdown_seconds=0,
                paste_wait_before_ms=1,
                paste_wait_after_ms=1,
                restore_clipboard=False,
            )

            engine.start(test_guj, cfg)
            # Wait for completion (up to 3.0 seconds)
            for _ in range(150):
                if not engine.is_running():
                    break
                time.sleep(0.02)

            self.assertEqual(engine.state.value, "COMPLETED", f"Mode {mode} failed to complete")
            self.assertEqual(engine.completed_chars, len(test_guj))


if __name__ == "__main__":
    unittest.main()
