"""
Translation module — wraps deep_translator with offline fallback.
"""

import json
import os
import re
from typing import Optional

from backend.config import SUPPORTED_LANGUAGES

# ---------------------------------------------------------------------------
# Load fallback translations
# ---------------------------------------------------------------------------
_FALLBACK_PATH = os.path.join(os.path.dirname(__file__), "translations_fallback.json")

with open(_FALLBACK_PATH, "r", encoding="utf-8") as f:
    _FALLBACK = json.load(f)


def _build_fallback_translation(
    text: str, decision: str, target_lang: str, feature_names: Optional[list] = None
) -> str:
    """
    Build a translated explanation using the pre-translated template components.
    Falls back to returning the original English text if the language isn't in the fallback.
    """
    if target_lang not in ("hi", "mr"):
        return text  # only EN/HI/MR supported; EN is already the source

    if decision == "denied":
        templates = _FALLBACK.get("denied_templates", {}).get(target_lang)
    else:
        templates = _FALLBACK.get("approved_templates", {}).get(target_lang)

    if not templates:
        return text

    feature_label_map = _FALLBACK.get("feature_labels", {}).get(target_lang, {})

    # Build translated sentence from components
    intro = templates["intro"]
    main_factors = templates.get("main_factors", "")

    # Extract feature mentions from the English text and replace them
    translated_text = text

    # Replace the intro
    if decision == "denied":
        translated_text = translated_text.replace(
            "Your loan application was declined.", intro
        )
        translated_text = translated_text.replace(
            "The main factors were:", main_factors
        )
        translated_text = translated_text.replace(
            "increasing risk", templates.get("increasing_risk", "increasing risk")
        )
        translated_text = translated_text.replace(
            "decreasing risk", templates.get("decreasing_risk", "decreasing risk")
        )
        translated_text = translated_text.replace(
            "impact", templates.get("impact", "impact")
        )
    else:
        translated_text = translated_text.replace(
            "Your loan application was approved.", intro
        )
        translated_text = translated_text.replace(
            "The main positive factors were:", main_factors
        )

    # Replace English feature labels with translated ones
    from backend.explainer import FEATURE_LABELS as EN_LABELS
    for feature_key, en_label in EN_LABELS.items():
        translated_label = feature_label_map.get(feature_key, en_label)
        translated_text = translated_text.replace(en_label, translated_label)

    return translated_text


def translate(
    text: str,
    target_lang: str,
    decision: str = "denied",
    feature_names: Optional[list] = None,
) -> str:
    """
    Translate text to the target language.

    Uses deep_translator.GoogleTranslator for live translation.
    Falls back to template-based offline translation on any failure.

    Args:
        text: English text to translate.
        target_lang: language code ('en', 'hi', 'mr').
        decision: 'approved' or 'denied' (used for fallback template selection).
        feature_names: optional list of feature names (used for fallback).

    Returns:
        Translated text string (never empty).
    """
    if target_lang == "en":
        return text

    # Map our lang codes to deep_translator language names
    lang_map = {"hi": "hindi", "mr": "marathi"}
    dl_lang = lang_map.get(target_lang)

    if not dl_lang:
        return text  # unsupported language, return English

    # Try live translation first
    try:
        from deep_translator import GoogleTranslator
        translated = GoogleTranslator(source="english", target=dl_lang).translate(text)
        if translated and translated.strip():
            return translated
        # Empty result — fall through to fallback
    except Exception:
        pass  # Network error, rate limit, etc. — use fallback

    # Offline fallback
    return _build_fallback_translation(text, decision, target_lang, feature_names)
