"""Component 3: Non-Standard Word (NSW) and suffix-aware expander for Manipuri."""

import re

# Meitei Mayek digits -> ASCII digits
_MEITEI_DIGITS = str.maketrans("꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹", "0123456789")

_UNITS = {
    0: "ꯐꯨꯟ",
    1: "ꯑꯃ",
    2: "ꯑꯅꯤ",
    3: "ꯑꯍꯨꯝ",
    4: "ꯃꯔꯤ",
    5: "ꯃꯉꯥ",
    6: "ꯇꯔꯨꯛ",
    7: "ꯇꯔꯦꯠ",
    8: "ꯅꯤꯄꯥꯜ",
    9: "ꯃꯥꯄꯜ",
}

_TEENS = {
    10: "ꯇꯔꯥ",
    11: "ꯇꯔꯥꯃꯥꯊꯣꯏ",
    12: "ꯇꯔꯥꯅꯤꯊꯣꯏ",
    13: "ꯇꯔꯥꯍꯨꯝꯗꯣꯏ",
    14: "ꯇꯔꯥꯃꯔꯤ",
    15: "ꯇꯔꯥꯃꯉꯥ",
    16: "ꯇꯔꯥꯇꯔꯨꯛ",
    17: "ꯇꯔꯥꯇꯔꯦꯠ",
    18: "ꯇꯔꯥꯅꯤꯄꯥꯜ",
    19: "ꯇꯔꯥꯃꯥꯄꯜ",
}

_TWENTIES_SUFFIX = {
    1: "ꯃꯥꯊꯣꯏ",
    2: "ꯅꯤꯊꯣꯏ",
    3: "ꯍꯨꯝꯗꯣꯏ",
    4: "ꯃꯔꯤ",
    5: "ꯃꯉꯥ",
    6: "ꯇꯔꯨꯛ",
    7: "ꯇꯔꯦꯠ",
    8: "ꯅꯤꯄꯥꯜ",
    9: "ꯃꯥꯄꯜ",
}

_TENS = {
    20: "ꯀꯨꯟ",
    30: "ꯀꯨꯟꯊ꯭ꯔꯥ",
    40: "ꯅꯤꯐꯨ",
    50: "ꯌꯥꯡꯈꯩ",
    60: "ꯍꯨꯝꯐꯨ",
    70: "ꯍꯨꯝꯐꯨꯇꯔꯥ",
    80: "ꯃꯔꯤꯐꯨ",
    90: "ꯃꯔꯤꯐꯨꯇꯔꯥ",
}

_HUNDRED_PREFIX = {
    1: "ꯆꯥꯃ",
    2: "ꯆꯥꯅꯤ",
    3: "ꯆꯥꯍꯨꯝ",
    4: "ꯆꯥꯃꯔꯤ",
    5: "ꯆꯥꯃꯉꯥ",
    6: "ꯆꯥꯇꯔꯨꯛ",
    7: "ꯆꯥꯇꯔꯦꯠ",
    8: "ꯆꯥꯅꯤꯄꯥꯜ",
    9: "ꯆꯥꯃꯥꯄꯜ",
}

# Common Romanized Manipuri suffixes attached to numbers (e.g. 2026-da, 5-gi)
_ROMAN_SUFFIX_TO_MEITEI = {
    "da": "ꯗꯥ",
    "ta": "ꯇꯥ",
    "gi": "ꯒꯤ",
    "ki": "ꯀꯤ",
    "na": "ꯅꯥ",
    "su": "ꯁꯨ",
    "bu": "ꯕꯨ",
    "pu": "ꯄꯨ",
    "dagi": "ꯗꯒꯤ",
    "tagi": "ꯇꯒꯤ",
    "gumna": "ꯒꯨꯝꯅꯥ",
    "subu": "ꯁꯨꯕꯨ",
    "lak": "ꯂꯛ",
}

_ABBREVIATIONS = {
    r"\bDr\.": "ꯗꯣꯛꯇꯔ",
    r"\bMr\.": "ꯃꯤꯁ꯭ꯇꯔ",
    r"\bMrs\.": "ꯃꯤꯁꯦꯁ",
    r"\bMs\.": "ꯃꯤꯁ",
    r"\bkm\b": "ꯀꯤꯂꯣꯃꯤꯇꯔ",
    r"\bkg\b": "ꯀꯤꯂꯣꯒ꯭ꯔꯥꯝ",
    r"\bcm\b": "ꯁꯦꯟꯇꯤꯃꯤꯇꯔ",
}

_SYMBOL_WORDS = {
    "&": " ꯑꯃꯁꯨꯡ ",
    "+": " ꯇꯤꯟꯁꯤꯟꯕ ",
    "=": " ꯃꯥꯟꯅꯕ ",
    "×": " ꯁꯔꯨꯛ ",
    "÷": " ꯌꯦꯟꯅꯕ ",
}

_CURRENCY_RE = re.compile(r"(?:₹|Rs\.?\s*)(\d+(?:\.\d+)?)")
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_DATE_RE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b")
_TIME_RE = re.compile(r"\b(\d{1,2}):(\d{2})(?:\s*(AM|PM|am|pm))?\b")
_DECIMAL_RE = re.compile(r"\b(\d+)\.(\d+)\b")
_NUM_WITH_SUFFIX_RE = re.compile(
    r"(\d+)-([A-Za-z\uabc0-\uabed]+)"
)
_STANDALONE_NUM_RE = re.compile(r"\b\d+\b")


def int_to_manipuri(n: int) -> str:
    """Convert a non-negative integer into spoken Meitei Mayek words."""
    if n < 0:
        return "ꯃꯥꯏꯅꯁ " + int_to_manipuri(-n)
    if n < 10:
        return _UNITS[n]
    if n < 20:
        return _TEENS[n]
    if n < 100:
        tens, rem = divmod(n, 10)
        base = _TENS[tens * 10]
        if rem == 0:
            return base
        if tens in (2, 3):
            return base + _TWENTIES_SUFFIX[rem]
        if tens in (7, 9):
            # 70 is humphutara, 71 is humphutara + mathoi, etc.
            return base + _TWENTIES_SUFFIX[rem]
        return f"{base} {_UNITS[rem]}"
    if n < 1000:
        hundreds, rem = divmod(n, 100)
        head = _HUNDRED_PREFIX[hundreds]
        return head if rem == 0 else f"{head} {int_to_manipuri(rem)}"
    if n < 100_000:
        thousands, rem = divmod(n, 1000)
        head = f"ꯂꯤꯁꯤꯡ {int_to_manipuri(thousands)}"
        return head if rem == 0 else f"{head} {int_to_manipuri(rem)}"
    if n < 10_000_000:
        lakhs, rem = divmod(n, 100_000)
        head = f"ꯂꯥꯛ {int_to_manipuri(lakhs)}"
        return head if rem == 0 else f"{head} {int_to_manipuri(rem)}"
    crores, rem = divmod(n, 10_000_000)
    head = f"ꯀ꯭ꯔꯣꯔ {int_to_manipuri(crores)}"
    return head if rem == 0 else f"{head} {int_to_manipuri(rem)}"


def _expand_decimal_str(num_str: str) -> str:
    if "." not in num_str:
        return int_to_manipuri(int(num_str))
    whole, frac = num_str.split(".", 1)
    frac_words = " ".join(_UNITS[int(d)] for d in frac)
    return f"{int_to_manipuri(int(whole))} ꯄꯣꯏꯟꯠ {frac_words}"


def _convert_suffix(suffix: str) -> str:
    return _ROMAN_SUFFIX_TO_MEITEI.get(suffix.lower(), suffix)


def expand_nsw(text: str) -> str:
    """Expand numbers, dates, times, currency, percentages, symbols, and suffixes."""
    text = text.translate(_MEITEI_DIGITS)

    for pattern, replacement in _ABBREVIATIONS.items():
        text = re.sub(pattern, replacement, text)

    # Currency: ₹500 or Rs. 500 -> ꯂꯨꯄꯥ ꯆꯥꯃꯉꯥ
    text = _CURRENCY_RE.sub(
        lambda m: f"ꯂꯨꯄꯥ {_expand_decimal_str(m.group(1))}", text
    )

    # Percentage: 50% -> ꯆꯥꯗꯥ ꯌꯥꯡꯈꯩ
    text = _PERCENT_RE.sub(
        lambda m: f"ꯆꯥꯗꯥ {_expand_decimal_str(m.group(1))}", text
    )

    # Dates: 12/06/2026 -> day month year
    text = _DATE_RE.sub(
        lambda m: (
            f"{int_to_manipuri(int(m.group(1)))} "
            f"{int_to_manipuri(int(m.group(2)))} "
            f"{int_to_manipuri(int(m.group(3)))}"
        ),
        text,
    )

    # Time: 9:30 AM -> ꯄꯨꯡ ꯃꯥꯄꯜ ꯃꯤꯅꯤꯠ ꯀꯨꯟꯊ꯭ꯔꯥ
    def _time_repl(m: re.Match[str]) -> str:
        hr = int_to_manipuri(int(m.group(1)))
        mn_val = int(m.group(2))
        if mn_val == 0:
            return f"ꯄꯨꯡ {hr}"
        return f"ꯄꯨꯡ {hr} ꯃꯤꯅꯤꯠ {int_to_manipuri(mn_val)}"

    text = _TIME_RE.sub(_time_repl, text)

    # Decimals: 3.5 -> ꯑꯍꯨꯝ ꯄꯣꯏꯟꯠ ꯃꯉꯥ
    text = _DECIMAL_RE.sub(lambda m: _expand_decimal_str(m.group(0)), text)

    # Numbers with attached suffixes: 2026-da -> ꯂꯤꯁꯤꯡ ꯑꯅꯤ ꯀꯨꯟꯊ꯭ꯔꯥꯇꯔꯨꯛ ꯗꯥ
    def _suffix_repl(m: re.Match[str]) -> str:
        num_word = int_to_manipuri(int(m.group(1)))
        sfx = _convert_suffix(m.group(2))
        return f"{num_word}{sfx}"

    text = _NUM_WITH_SUFFIX_RE.sub(_suffix_repl, text)

    # Remaining standalone numbers (including long IDs/phone numbers >= 10 digits digit-by-digit)
    def _num_repl(m: re.Match[str]) -> str:
        raw = m.group(0)
        if len(raw) >= 10:
            return " ".join(_UNITS[int(d)] for d in raw)
        return int_to_manipuri(int(raw))

    text = _STANDALONE_NUM_RE.sub(_num_repl, text)

    for sym, word in _SYMBOL_WORDS.items():
        text = text.replace(sym, word)

    return re.sub(r"\s+", " ", text).strip()
