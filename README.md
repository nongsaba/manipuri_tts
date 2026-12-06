# Manipuri-TTS

An open, general-purpose Manipuri (Meiteilon) Text-to-Speech project built around a canonical **Meitei Mayek** text normalization pipeline and a monolingual **VITS** acoustic/vocoder architecture.

## Phase 1: `manipuri_normalizer`

Converts raw Manipuri text (Meitei Mayek, Bengali script, or Romanized input) into clean, validated, TTS-ready **Meitei Mayek**:

1. **Script Detector & Unifier** *(upcoming)* — Unifies Bengali script / Romanized Manipuri into Meitei Mayek.
2. **Unicode & Orthographic Cleaner** — NFC normalization, invisible char removal, diacritic ordering, punctuation standardization.
3. **NSW & Suffix-Aware Expander** *(upcoming)* — Expands numbers, dates, currency, and abbreviations while respecting attached Manipuri suffixes.
4. **Loanword & OOV Handler** *(upcoming)* — Maps common borrowed words to phonetic Meitei Mayek.
5. **Pronunciation & Tone Patcher** *(upcoming)* — Exception lexicon & *Lum Iyek* (`꯬`) tone enforcement.
6. **Strict Vocabulary Validator** — Guarantees 100% whitelist compliance before training or inference.

## Installation (Local or Google Colab)

```bash
pip install -e ".[dev]"
pytest
```
