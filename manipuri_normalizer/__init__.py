"""Manipuri (Meiteilon) text normalizer targeting canonical Meitei Mayek."""

from manipuri_normalizer.pipeline import ManipuriNormalizer
from manipuri_normalizer.validator import (
    TTS_WHITELIST,
    ValidationError,
    ValidationResult,
    validate_text,
)

__all__ = [
    "ManipuriNormalizer",
    "TTS_WHITELIST",
    "ValidationError",
    "ValidationResult",
    "validate_text",
]
