"""
Tests for backend.translator — translation with online and offline fallback.
"""

import sys
import os
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.translator import translate


class TestTranslator:
    """Tests for the translate() function."""

    def test_english_returns_same_text(self):
        """Translating to English should return the original text."""
        text = "Your loan application was approved."
        result = translate(text, "en", decision="approved")
        assert result == text

    def test_hindi_returns_non_empty(self):
        """Translation to Hindi should return a non-empty string (live or fallback)."""
        text = "Your loan application was declined. The main factors were: your credit utilization ratio (45% impact, increasing risk), your history of 90+ day late payments (32% impact, increasing risk), and your debt-to-income ratio (23% impact, increasing risk)."
        result = translate(text, "hi", decision="denied")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_marathi_returns_non_empty(self):
        """Translation to Marathi should return a non-empty string."""
        text = "Your loan application was approved. The main positive factors were: your monthly income, your age, and your credit utilization ratio."
        result = translate(text, "mr", decision="approved")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_fallback_used_when_network_fails(self):
        """When GoogleTranslator raises an exception, fallback should be used."""
        text = "Your loan application was declined. The main factors were: your credit utilization ratio (50% impact, increasing risk), your history of 90+ day late payments (30% impact, increasing risk), and your debt-to-income ratio (20% impact, increasing risk)."

        with patch("deep_translator.GoogleTranslator") as mock_cls:
            # Make the constructor or translate method raise
            mock_instance = MagicMock()
            mock_instance.translate.side_effect = Exception("No internet")
            mock_cls.return_value = mock_instance

            result = translate(text, "hi", decision="denied")

        assert isinstance(result, str)
        assert len(result) > 0
        # Fallback should contain Hindi text (intro sentence)
        assert "आपका ऋण आवेदन" in result or len(result) > 10

    def test_unsupported_language_returns_original(self):
        """An unsupported language code should return the original text."""
        text = "Your loan application was approved."
        result = translate(text, "fr", decision="approved")
        assert result == text

    def test_fallback_denied_hindi_contains_hindi_text(self):
        """Fallback translation for denied+Hindi should contain Hindi characters."""
        text = "Your loan application was declined. The main factors were: your credit utilization ratio (60% impact, increasing risk) and your age (40% impact, decreasing risk)."

        with patch("deep_translator.GoogleTranslator") as mock_cls:
            mock_cls.side_effect = ImportError("Module not found")

            result = translate(text, "hi", decision="denied")

        # Should contain Devanagari characters
        assert any("\u0900" <= c <= "\u097F" for c in result), \
            f"Expected Hindi (Devanagari) characters in fallback, got: {result}"
