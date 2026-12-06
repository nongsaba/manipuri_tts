"""Component 4: Loanword and Out-of-Vocabulary (OOV) Latin word handler."""

import json
import re
from importlib import resources
from pathlib import Path
from typing import Mapping

from manipuri_normalizer.script_unifier import roman_word_to_meitei

_LATIN_WORD_RE = re.compile(r"\b[A-Za-z]+\b")


def load_default_loanwords() -> dict[str, str]:
    """Load the bundled English/borrowed word -> Meitei Mayek lexicon."""
    data_file = resources.files("manipuri_normalizer.data").joinpath(
        "loanwords.json"
    )
    return json.loads(data_file.read_text(encoding="utf-8"))


class LoanwordHandler:
    """Maps borrowed Latin words to phonetic Meitei Mayek via lexicon + fallback."""

    def __init__(
        self,
        lexicon: Mapping[str, str] | None = None,
        extra_lexicon_path: str | Path | None = None,
    ) -> None:
        self.lexicon: dict[str, str] = (
            dict(lexicon) if lexicon is not None else load_default_loanwords()
        )
        if extra_lexicon_path is not None:
            extra = json.loads(
                Path(extra_lexicon_path).read_text(encoding="utf-8")
            )
            self.lexicon.update({k.lower(): v for k, v in extra.items()})

    def handle(self, text: str) -> str:
        """Replace Latin words with lexicon entries or phonetic Meitei Mayek fallback."""

        def _replace(match: re.Match[str]) -> str:
            word = match.group(0)
            key = word.lower()
            if key in self.lexicon:
                return self.lexicon[key]
            return roman_word_to_meitei(word)

        return _LATIN_WORD_RE.sub(_replace, text)
