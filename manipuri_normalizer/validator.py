"""Component 6: Strict Meitei Mayek vocabulary validator (quality gate)."""

from dataclasses import dataclass

# 27 Iyek Ipee (U+ABC0..U+ABDA)
MEITEI_BASE_LETTERS = frozenset(chr(cp) for cp in range(0xABC0, 0xABDB))

# 8 Lonsum final consonants (U+ABDB..U+ABE2)
MEITEI_LONSUM = frozenset(chr(cp) for cp in range(0xABDB, 0xABE3))

# Cheitap vowel signs + Nung (U+ABE3..U+ABEA), Lum Iyek (U+ABEC), Apun Iyek (U+ABED)
MEITEI_MODIFIERS = frozenset(
    [chr(cp) for cp in range(0xABE3, 0xABEB)] + ["\uabec", "\uabed"]
)

# Allowed prosody / spacing tokens for TTS
ALLOWED_PUNCTUATION = frozenset(" .,?!-")

# Complete canonical TTS character whitelist (note: digits U+ABF0..U+ABF9 are excluded;
# they must be expanded into words before reaching the validator).
TTS_WHITELIST: frozenset[str] = (
    MEITEI_BASE_LETTERS | MEITEI_LONSUM | MEITEI_MODIFIERS | ALLOWED_PUNCTUATION
)


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating normalized text against the Meitei Mayek TTS whitelist."""

    is_valid: bool
    text: str
    invalid_chars: tuple[str, ...] = ()


class ValidationError(ValueError):
    """Raised when normalized text contains characters outside the TTS whitelist."""


def validate_text(text: str, strict: bool = False) -> ValidationResult:
    """Check that all characters in `text` belong to `TTS_WHITELIST`."""
    invalid = tuple(sorted({ch for ch in text if ch not in TTS_WHITELIST}))
    is_valid = len(invalid) == 0
    if strict and not is_valid:
        raise ValidationError(
            f"Text contains non-whitelist characters: {invalid!r}"
        )
    return ValidationResult(is_valid=is_valid, text=text, invalid_chars=invalid)
