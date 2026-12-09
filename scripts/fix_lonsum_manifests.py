"""Fast in-place fixer for Meitei Mayek manifests converted from Bengali script.

Replaces over-applied Apun Iyek (꯭) and bare word-final consonants with proper
Meitei Mayek Lonsum codas (ꯛ ꯜ ꯝ ꯞ ꯟ ꯠ ꯡ) and syllable-final ꯏ, without
re-processing any audio files.
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from manipuri_normalizer.unicode_cleaner import clean_unicode
from manipuri_normalizer.validator import validate_text

_BASE_TO_LONSUM = {
    "ꯀ": "ꯛ",
    "ꯂ": "ꯜ",
    "ꯃ": "ꯝ",
    "ꯄ": "ꯞ",
    "ꯅ": "ꯟ",
    "ꯇ": "ꯠ",
    "ꯉ": "ꯡ",
}

_WORD_FINAL_LONSUM = {
    "ꯀ": "ꯛ",
    "ꯉ": "ꯡ",
    "ꯇ": "ꯠ",
    "ꯂ": "ꯜ",
    "ꯄ": "ꯞ",
    "ꯃ": "ꯝ",
}

# Match <base> + Apun Iyek (꯭) NOT followed by true cluster liquids/glides (ꯔ ꯋ ꯌ)
_LONSUM_APUN_RE = re.compile(r"([ꯀꯂꯃꯄꯅꯇꯉ])꯭(?![ꯔꯋꯌ])")
_MEITEI_WORD_RE = re.compile(r"[\uabc0-\uabed]+")
_OPEN_FINAL_EXCEPTIONS = frozenset({"ꯑꯃ"})


def fix_meitei_lonsum(text: str) -> str:
    """Convert Bengali-style Apun Iyek codas and bare word-final codas to Lonsum."""
    # 1. Syllable-final য়্ (mapped earlier as ꯌ꯭) -> ꯏ
    text = text.replace("ꯌ꯭", "ꯏ")

    # 2. Mid-word coda + ꯭ -> Lonsum (preserves true clusters like ꯗ꯭ꯔ, ꯄ꯭ꯋ)
    text = _LONSUM_APUN_RE.sub(lambda m: _BASE_TO_LONSUM[m.group(1)], text)

    # 3. Bare word-final Manipuri codas -> Lonsum
    def _fix_word(match: re.Match[str]) -> str:
        word = match.group(0)
        if (
            len(word) >= 2
            and word not in _OPEN_FINAL_EXCEPTIONS
            and word[-1] in _WORD_FINAL_LONSUM
            and word[-2] != "꯭"
        ):
            return word[:-1] + _WORD_FINAL_LONSUM[word[-1]]
        return word

    text = _MEITEI_WORD_RE.sub(_fix_word, text)
    return clean_unicode(text, normalize_punct=True)


def process_manifest(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    rows: list[list[str]] = []
    changed = 0
    with path.open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="|"):
            if len(row) < 3:
                continue
            orig = row[2]
            fixed = fix_meitei_lonsum(orig)
            validate_text(fixed, strict=True)
            if fixed != orig:
                changed += 1
            rows.append([row[0], row[1], fixed])

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="|")
        writer.writerows(rows)
    return len(rows), changed


def main() -> None:
    parser = argparse.ArgumentParser(description="Fix Lonsum codas in VITS manifests.")
    parser.add_argument("dataset_dir", type=Path, help="Prepared dataset directory (e.g. /content/dataset_vits_hf).")
    args = parser.parse_args()

    for fname in ["metadata_all.csv", "metadata_train.csv", "metadata_val.csv"]:
        total, changed = process_manifest(args.dataset_dir / fname)
        if total:
            print(f"{fname}: updated {changed}/{total} rows")


if __name__ == "__main__":
    main()
