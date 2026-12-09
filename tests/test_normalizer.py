"""Unit tests for Phase 1 Manipuri Text Normalizer."""

import pytest

from manipuri_normalizer import ManipuriNormalizer, ValidationError, validate_text
from manipuri_normalizer.nsw_expander import int_to_manipuri
from manipuri_normalizer.patcher import PronunciationPatcher
from manipuri_normalizer.script_unifier import bengali_to_meitei, roman_word_to_meitei


def test_clean_unicode_and_punctuation():
    norm = ManipuriNormalizer()
    raw = "ꯀꯣꯛ\u200d   ꯁꯝ꯫  “ꯍꯦꯂꯣ” — ꯇꯥꯕ!"
    expected = "ꯀꯣꯛ ꯁꯝ. ꯍꯦꯂꯣ, ꯇꯥꯕ!"
    assert norm.normalize(raw) == expected


def test_combining_mark_ordering():
    norm = ManipuriNormalizer()
    # Lum Iyek (꯬) before vowel sign (ꯥ) should be reordered to vowel -> Lum Iyek
    raw = "ꯀ\uabec\uabe5"
    expected = "ꯀ\uabe5\uabec"
    assert norm.normalize(raw) == expected


def test_nsw_numbers_and_suffixes():
    assert int_to_manipuri(0) == "ꯐꯨꯟ"
    assert int_to_manipuri(5) == "ꯃꯉꯥ"
    assert int_to_manipuri(23) == "ꯀꯨꯟꯍꯨꯝꯗꯣꯏ"
    assert int_to_manipuri(2026) == "ꯂꯤꯁꯤꯡ ꯑꯅꯤ ꯀꯨꯟꯇꯔꯨꯛ"

    norm = ManipuriNormalizer()
    res = norm.normalize_and_validate("2026-da ₹500 50%", strict=True)
    assert res.is_valid
    assert "ꯂꯤꯁꯤꯡ ꯑꯅꯤ ꯀꯨꯟꯇꯔꯨꯛꯗꯥ" in res.text
    assert "ꯂꯨꯄꯥ ꯆꯥꯃꯉꯥ" in res.text
    assert "ꯆꯥꯗꯥ ꯌꯥꯡꯈꯩ" in res.text


def test_meitei_digits_and_dates():
    norm = ManipuriNormalizer()
    res = norm.normalize_and_validate("꯱꯲/꯰꯶/꯲꯰꯲꯶ 9:30", strict=True)
    assert res.is_valid
    assert "ꯄꯨꯡ ꯃꯥꯄꯜ ꯃꯤꯅꯤꯠ ꯀꯨꯟꯊ꯭ꯔꯥ" in res.text


def test_bengali_to_meitei_unifier():
    converted = bengali_to_meitei("মীতৈ ময়েক্")
    res = validate_text(converted, strict=True)
    assert res.is_valid
    assert converted == "ꯃꯤꯇꯩ ꯃꯌꯦꯛ"

    # Real Manipuri Bengali-script patterns: mid-word Lonsum, য়্ -> ꯏ, true clusters preserved
    assert bengali_to_meitei("য়াম্না") == "ꯌꯥꯝꯅꯥ"
    assert bengali_to_meitei("পাংথোক্পা ঙম্গনী") == "ꯄꯥꯡꯊꯣꯛꯄꯥ ꯉꯝꯒꯅꯤ"
    assert bengali_to_meitei("হায়্দুনা") == "ꯍꯥꯏꯗꯨꯅꯥ"
    assert bengali_to_meitei("য়াখিদ্রে") == "ꯌꯥꯈꯤꯗ꯭ꯔꯦ"
    assert bengali_to_meitei("মসম") == "ꯃꯁꯝ"
    assert bengali_to_meitei("অম") == "ꯑꯃ"


def test_fix_lonsum_manifests_helper():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from fix_lonsum_manifests import fix_meitei_lonsum

    assert fix_meitei_lonsum("ꯌꯥꯃ꯭ꯅꯥ ꯍꯔꯥꯑꯣꯖꯔꯦ.") == "ꯌꯥꯝꯅꯥ ꯍꯔꯥꯑꯣꯖꯔꯦ."
    assert fix_meitei_lonsum("ꯀꯅꯥꯅꯥ ꯄꯥꯉ꯭ꯊꯣꯀ꯭ꯄꯥ ꯉꯃ꯭ꯒꯅꯤ.") == "ꯀꯅꯥꯅꯥ ꯄꯥꯡꯊꯣꯛꯄꯥ ꯉꯝꯒꯅꯤ."
    assert fix_meitei_lonsum("ꯆꯦꯂ꯭ꯍꯧꯔꯒꯦ ꯍꯥꯌ꯭ꯗꯨꯅꯥ,ꯃꯧꯄ꯭ꯋꯥꯅꯥ ꯌꯥꯈꯤꯗ꯭ꯔꯦ.") == "ꯆꯦꯜꯍꯧꯔꯒꯦ ꯍꯥꯏꯗꯨꯅꯥ, ꯃꯧꯄ꯭ꯋꯥꯅꯥ ꯌꯥꯈꯤꯗ꯭ꯔꯦ."
    assert fix_meitei_lonsum("ꯃꯍꯩ, ꯖꯨꯃ꯭ꯖꯨꯃ ꯂꯥꯎꯅꯥ.") == "ꯃꯍꯩ, ꯖꯨꯝꯖꯨꯝ ꯂꯥꯎꯅꯥ."


def test_romanized_manipuri_mode():
    norm = ManipuriNormalizer(romanized_manipuri=True)
    res = norm.normalize_and_validate("khurumjari", strict=True)
    assert res.is_valid
    assert roman_word_to_meitei("khurumjari").startswith("ꯈ")


def test_loanword_handler_clears_latin():
    norm = ManipuriNormalizer()
    res = norm.normalize_and_validate("ꯃꯤꯇꯩ school computer", strict=True)
    assert res.is_valid
    assert "ꯁ꯭ꯀꯨꯜ" in res.text
    assert "ꯀꯝꯄ꯭ꯌꯨꯇꯔ" in res.text


def test_pronunciation_patcher():
    patcher = PronunciationPatcher(patches={"ꯀꯥꯕ": "ꯀꯥ꯬ꯕ"})
    assert patcher.apply("ꯀꯥꯕ ꯇꯧꯕ") == "ꯀꯥ꯬ꯕ ꯇꯧꯕ"


def test_validator_rejects_unhandled_symbols_in_strict_mode():
    res = validate_text("ꯃꯤꯇꯩ #test")
    assert not res.is_valid
    assert "#" in res.invalid_chars

    with pytest.raises(ValidationError):
        validate_text("ꯃꯤꯇꯩ #", strict=True)
