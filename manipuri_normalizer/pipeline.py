"""Phase 1: Manipuri Text Normalization Pipeline."""

from pathlib import Path

from manipuri_normalizer.loanword_handler import LoanwordHandler
from manipuri_normalizer.nsw_expander import expand_nsw
from manipuri_normalizer.patcher import PronunciationPatcher
from manipuri_normalizer.script_unifier import unify_script
from manipuri_normalizer.unicode_cleaner import clean_unicode
from manipuri_normalizer.validator import ValidationResult, validate_text


class ManipuriNormalizer:
    """Sequential 6-stage pipeline converting raw text into canonical Meitei Mayek."""

    def __init__(
        self,
        romanized_manipuri: bool = False,
        extra_loanwords_path: str | Path | None = None,
        extra_patches_path: str | Path | None = None,
    ) -> None:
        self.romanized_manipuri = romanized_manipuri
        self.loanword_handler = LoanwordHandler(
            extra_lexicon_path=extra_loanwords_path
        )
        self.patcher = PronunciationPatcher(
            extra_patches_path=extra_patches_path
        )

    def normalize(
        self, text: str, romanized_manipuri: bool | None = None
    ) -> str:
        """Run all normalization stages and return cleaned Meitei Mayek text."""
        if not text:
            return ""

        use_roman = (
            self.romanized_manipuri
            if romanized_manipuri is None
            else romanized_manipuri
        )

        # 1. Unicode pre-clean (NFC, invisible chars; preserve ':' and '.' for NSW)
        step = clean_unicode(text, normalize_punct=False)
        # 2. Script Unifier (Bengali -> Meitei Mayek; optional Romanized -> Meitei Mayek)
        step = unify_script(step, romanized_manipuri=use_roman)
        # 3. NSW & Suffix-Aware Expander (numbers, dates, currency, suffixes)
        step = expand_nsw(step)
        # 4. Loanword & OOV Latin Handler
        if not use_roman:
            step = self.loanword_handler.handle(step)
        # 5. Final Unicode, punctuation & spacing cleanup
        step = clean_unicode(step, normalize_punct=True)
        # 6. Pronunciation & Tone Patcher
        step = self.patcher.apply(step)
        return step

    def normalize_and_validate(
        self,
        text: str,
        strict: bool = False,
        romanized_manipuri: bool | None = None,
    ) -> ValidationResult:
        """Normalize `text` and run the Component 6 whitelist quality gate."""
        normalized = self.normalize(text, romanized_manipuri=romanized_manipuri)
        return validate_text(normalized, strict=strict)
