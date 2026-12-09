"""Component 2: Unicode and orthographic canonicalizer for Meitei Mayek."""

import re
import unicodedata

# Invisible / zero-width characters to strip before tokenization
_INVISIBLE_CHARS_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u00ad]")

# Combining mark ordering: Cheitap vowel signs -> Nung -> Lum Iyek
_VOWEL_SIGNS = "\uabe3\uabe4\uabe5\uabe6\uabe7\uabe8\uabe9"
_NUNG = "\uabea"
_LUM_IYEK = "\uabec"
_COMBINING_SEQ_RE = re.compile(
    rf"([{_VOWEL_SIGNS}{_NUNG}{_LUM_IYEK}]{{2,}})"
)

# Punctuation normalization mapping for TTS prosody consistency
_PUNCT_MAP = str.maketrans(
    {
        "\uabeb": ".",  # Meitei Mayek Cheikhei (꯫) -> period
        "\u0964": ".",  # Devanagari/Bengali danda (।) -> period
        "\u0965": ".",  # Double danda (॥) -> period
        "\u2026": ".",  # Ellipsis (…) -> period
        "\u2014": ",",  # Em-dash (—) -> comma pause
        "\u2013": "-",  # En-dash (–) -> hyphen
        "\u201c": "",   # Left double quote
        "\u201d": "",   # Right double quote
        "\u2018": "",   # Left single quote
        "\u2019": "",   # Right single quote
        '"': "",
        "'": "",
        "/": " ",
        ";": ",",
        ":": ",",
    }
)

_MULTISPACE_RE = re.compile(r"\s+")
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([.,?!])")
_SPACE_AFTER_PUNCT_RE = re.compile(r"([.,?!])([^\s.,?!])")


def _sort_combining_marks(match: re.Match[str]) -> str:
    """Order Meitei Mayek syllable modifiers canonically: vowel -> nung -> lum iyek."""
    chars = match.group(1)
    vowels = [c for c in chars if c in _VOWEL_SIGNS]
    nungs = [c for c in chars if c == _NUNG]
    lums = [c for c in chars if c == _LUM_IYEK]
    others = [c for c in chars if c not in _VOWEL_SIGNS + _NUNG + _LUM_IYEK]
    return "".join(vowels + nungs + lums + others)


def clean_unicode(text: str, normalize_punct: bool = True) -> str:
    """Normalize Unicode, strip invisible chars, order diacritics, and optionally standardize punctuation."""
    text = unicodedata.normalize("NFC", text)
    text = _INVISIBLE_CHARS_RE.sub("", text)
    text = _COMBINING_SEQ_RE.sub(_sort_combining_marks, text)
    if normalize_punct:
        text = text.translate(_PUNCT_MAP)
        text = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
        text = _SPACE_AFTER_PUNCT_RE.sub(r"\1 \2", text)
    text = _MULTISPACE_RE.sub(" ", text).strip()
    return text
