"""Component 1: Script detector and unifier (Bengali / Romanized -> Meitei Mayek)."""

import re

# Bengali independent vowels -> Meitei Mayek
_BN_INDEP_VOWELS = {
    "অ": "ꯑ",
    "আ": "ꯑꯥ",
    "ই": "ꯏ",
    "ঈ": "ꯏ",
    "উ": "ꯎ",
    "ঊ": "ꯎ",
    "ঋ": "ꯔꯤ",
    "এ": "ꯑꯦ",
    "ঐ": "ꯑꯩ",
    "ও": "ꯑꯣ",
    "ঔ": "ꯑꯧ",
}

# Bengali dependent vowel signs (matras) -> Meitei Mayek Cheitap
_BN_MATRAS = {
    "া": "ꯥ",
    "ি": "ꯤ",
    "ী": "ꯤ",
    "ু": "ꯨ",
    "ূ": "ꯨ",
    "ৃ": "꯭ꯔꯤ",
    "ে": "ꯦ",
    "ৈ": "ꯩ",
    "ো": "ꯣ",
    "ৌ": "ꯧ",
}

# Bengali consonants -> Meitei Mayek Iyek Ipee
_BN_CONSONANTS = {
    "ক": "ꯀ",
    "খ": "ꯈ",
    "গ": "ꯒ",
    "ঘ": "ꯘ",
    "ঙ": "ꯉ",
    "চ": "ꯆ",
    "ছ": "ꯆ",
    "জ": "ꯖ",
    "ঝ": "ꯓ",
    "ঞ": "ꯅ",
    "ট": "ꯇ",
    "ঠ": "ꯊ",
    "ড": "ꯗ",
    "ঢ": "ꯙ",
    "ণ": "ꯅ",
    "ত": "ꯇ",
    "থ": "ꯊ",
    "দ": "ꯗ",
    "ধ": "ꯙ",
    "ন": "ꯅ",
    "প": "ꯄ",
    "ফ": "ꯐ",
    "ব": "ꯕ",
    "ভ": "ꯚ",
    "ম": "ꯃ",
    "য": "ꯖ",
    "\u09df": "ꯌ",  # য় (YYA)
    "র": "ꯔ",
    "ল": "ꯂ",
    "শ": "ꯁ",
    "ষ": "ꯁ",
    "স": "ꯁ",
    "হ": "ꯍ",
    "\u09dc": "ꯔ",  # ড় (RRA)
    "\u09dd": "ꯔ",  # ঢ় (RHA)
    "ৱ": "ꯋ",
}

# Bengali coda/final consonants -> Meitei Mayek Lonsum
_BN_TO_LONSUM = {
    "ক": "ꯛ",
    "ল": "ꯜ",
    "ম": "ꯝ",
    "প": "ꯞ",
    "ন": "ꯟ",
    "ণ": "ꯟ",
    "ত": "ꯠ",
    "ঙ": "ꯡ",
}

_BN_HASANT = "্"
_BN_KHANDA_TA = "ৎ"
_BN_ANUSVARA = "ং"
_BN_CHANDRABINDU = "ঁ"
_BN_VISARGA = "ঃ"

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BENGALI_TOKEN_RE = re.compile(r"[\u0980-\u09FF]+")
_LATIN_TOKEN_RE = re.compile(r"[A-Za-z]+")

# Romanized Manipuri -> Meitei Mayek mappings (longest-match first)
_ROMAN_CONSONANTS = [
    ("kh", "ꯈ"),
    ("ng", "ꯉ"),
    ("th", "ꯊ"),
    ("ph", "ꯐ"),
    ("ch", "ꯆ"),
    ("jh", "ꯓ"),
    ("gh", "ꯘ"),
    ("dh", "ꯙ"),
    ("bh", "ꯚ"),
    ("sh", "ꯁ"),
    ("k", "ꯀ"),
    ("g", "ꯒ"),
    ("c", "ꯆ"),
    ("j", "ꯖ"),
    ("t", "ꯇ"),
    ("d", "ꯗ"),
    ("n", "ꯅ"),
    ("p", "ꯄ"),
    ("b", "ꯕ"),
    ("m", "ꯃ"),
    ("y", "ꯌ"),
    ("r", "ꯔ"),
    ("l", "ꯂ"),
    ("w", "ꯋ"),
    ("s", "ꯁ"),
    ("h", "ꯍ"),
    ("f", "ꯐ"),
    ("v", "ꯕ"),
    ("z", "ꯖ"),
]

_ROMAN_LONSUM = {
    "ng": "ꯡ",
    "k": "ꯛ",
    "l": "ꯜ",
    "m": "ꯝ",
    "p": "ꯞ",
    "n": "ꯟ",
    "t": "ꯠ",
}

_ROMAN_VOWELS_INDEP = [
    ("aa", "ꯑꯥ"),
    ("ei", "ꯑꯩ"),
    ("ai", "ꯑꯩ"),
    ("ou", "ꯑꯧ"),
    ("au", "ꯑꯧ"),
    ("ee", "ꯏ"),
    ("oo", "ꯎ"),
    ("a", "ꯑ"),
    ("i", "ꯏ"),
    ("u", "ꯎ"),
    ("e", "ꯑꯦ"),
    ("o", "ꯑꯣ"),
]

_ROMAN_VOWELS_DEP = [
    ("aa", "ꯥ"),
    ("ei", "ꯩ"),
    ("ai", "ꯩ"),
    ("ou", "ꯧ"),
    ("au", "ꯧ"),
    ("ee", "ꯤ"),
    ("oo", "ꯨ"),
    ("a", ""),   # inherent vowel on base consonant
    ("i", "ꯤ"),
    ("u", "ꯨ"),
    ("e", "ꯦ"),
    ("o", "ꯣ"),
]


# Consonants that legitimately form true onset clusters with Apun Iyek (e.g., প্র, ক্র, দ্র, প্ব)
_BN_CLUSTER_SECOND = frozenset({"র", "ৱ", "য", "\u09df"})
# Word-final bare consonants (without hasant) that are closed Lonsum codas in Manipuri
_BN_WORD_FINAL_LONSUM = {
    "ক": "ꯛ",
    "ঙ": "ꯡ",
    "ত": "ꯠ",
    "ল": "ꯜ",
    "প": "ꯞ",
    "ম": "ꯝ",
}
_BN_OPEN_FINAL_EXCEPTIONS = frozenset({"অম"})


def bengali_to_meitei(text: str) -> str:
    """Convert Bengali-script Manipuri text into Meitei Mayek."""
    text = text.translate(_BN_DIGITS)
    # Collapse decomposed nukta forms (e.g. য + ় -> য়) before mapping
    text = (
        text.replace("\u09af\u09bc", "\u09df")
        .replace("\u09a1\u09bc", "\u09dc")
        .replace("\u09a2\u09bc", "\u09dd")
    )

    def _convert_word(match: re.Match[str]) -> str:
        word = match.group(0)
        out: list[str] = []
        i = 0
        n = len(word)
        while i < n:
            ch = word[i]
            if ch in _BN_INDEP_VOWELS:
                out.append(_BN_INDEP_VOWELS[ch])
                i += 1
            elif ch in _BN_MATRAS:
                out.append(_BN_MATRAS[ch])
                i += 1
            elif ch == _BN_KHANDA_TA:
                out.append("ꯠ")
                i += 1
            elif ch == _BN_ANUSVARA:
                out.append("ꯡ")
                i += 1
            elif ch == _BN_CHANDRABINDU:
                out.append("ꯪ")
                i += 1
            elif ch == _BN_VISARGA:
                i += 1
            elif ch in _BN_CONSONANTS:
                # Check for hasant (virama) after consonant
                if i + 1 < n and word[i + 1] == _BN_HASANT:
                    next_c = word[i + 2] if i + 2 < n else ""
                    if ch == "\u09df":
                        # Syllable-final য়্ (e.g. হায়্দুনা -> ꯍꯥꯏꯗꯨꯅꯥ)
                        out.append("ꯏ")
                    elif next_c in _BN_CLUSTER_SECOND:
                        # True onset cluster (e.g. খিদ্রে -> ꯈꯤꯗ꯭ꯔꯦ, মৌপ্বানা -> ꯃꯧꯄ꯭ꯋꯥꯅꯥ)
                        out.append(_BN_CONSONANTS[ch] + "꯭")
                    elif ch in _BN_TO_LONSUM:
                        # Syllable-closing coda (e.g. যাম্না -> ꯌꯥꯝꯅꯥ, পাংথোক্পা -> ꯄꯥꯡꯊꯣꯛꯄꯥ)
                        out.append(_BN_TO_LONSUM[ch])
                    elif next_c in _BN_CONSONANTS:
                        out.append(_BN_CONSONANTS[ch] + "꯭")
                    else:
                        out.append(_BN_CONSONANTS[ch])
                    i += 2
                elif (
                    i == n - 1
                    and n >= 2
                    and ch in _BN_WORD_FINAL_LONSUM
                    and word not in _BN_OPEN_FINAL_EXCEPTIONS
                ):
                    # Word-final bare Manipuri coda without explicit hasant (e.g. মসম -> ꯃꯁꯝ)
                    out.append(_BN_WORD_FINAL_LONSUM[ch])
                    i += 1
                else:
                    out.append(_BN_CONSONANTS[ch])
                    i += 1
            else:
                out.append(ch)
                i += 1
        return "".join(out)

    return _BENGALI_TOKEN_RE.sub(_convert_word, text)


def roman_word_to_meitei(word: str) -> str:
    """Convert a single Romanized Manipuri word into Meitei Mayek."""
    w = word.lower()
    out: list[str] = []
    i = 0
    n = len(w)
    expecting_vowel = False

    while i < n:
        if expecting_vowel:
            matched_v = False
            for rv, mv in _ROMAN_VOWELS_DEP:
                if w.startswith(rv, i):
                    out.append(mv)
                    i += len(rv)
                    matched_v = True
                    break
            expecting_vowel = False
            if matched_v:
                continue
            # No vowel after consonant -> if at word end, convert previous to Lonsum if possible
            if i == n:
                break

        # At word end, prefer Lonsum for final codas
        rem = w[i:]
        if rem in _ROMAN_LONSUM and out:
            out.append(_ROMAN_LONSUM[rem])
            break

        # Match consonant onset
        matched_c = False
        for rc, mc in _ROMAN_CONSONANTS:
            if w.startswith(rc, i):
                # Check if this consonant is followed by another consonant (coda before onset)
                next_i = i + len(rc)
                is_followed_by_vowel = any(
                    w.startswith(rv, next_i) for rv, _ in _ROMAN_VOWELS_DEP
                )
                if not is_followed_by_vowel and rc in _ROMAN_LONSUM and out:
                    out.append(_ROMAN_LONSUM[rc])
                    i = next_i
                    expecting_vowel = False
                else:
                    out.append(mc)
                    i = next_i
                    expecting_vowel = True
                matched_c = True
                break
        if matched_c:
            continue

        # Match independent vowel
        matched_iv = False
        for rv, mv in _ROMAN_VOWELS_INDEP:
            if w.startswith(rv, i):
                out.append(mv)
                i += len(rv)
                expecting_vowel = False
                matched_iv = True
                break
        if matched_iv:
            continue

        # Fallback: skip unknown character
        i += 1

    return "".join(out)


def unify_script(text: str, romanized_manipuri: bool = False) -> str:
    """Convert Bengali-script (and optionally Romanized Manipuri) text to Meitei Mayek."""
    text = bengali_to_meitei(text)
    if romanized_manipuri:
        text = _LATIN_TOKEN_RE.sub(
            lambda m: roman_word_to_meitei(m.group(0)), text
        )
    return text
