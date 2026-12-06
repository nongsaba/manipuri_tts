"""Component 5: Pronunciation and tone patcher (zero-retraining exception layer)."""

import json
import re
from importlib import resources
from pathlib import Path
from typing import Mapping


def load_default_patches() -> dict[str, str]:
    """Load the bundled pronunciation/tone exception dictionary."""
    data_file = resources.files("manipuri_normalizer.data").joinpath(
        "pronunciation_patches.json"
    )
    return json.loads(data_file.read_text(encoding="utf-8"))


class PronunciationPatcher:
    """Applies exact word-level pronunciation or Lum Iyek tone patches."""

    def __init__(
        self,
        patches: Mapping[str, str] | None = None,
        extra_patches_path: str | Path | None = None,
    ) -> None:
        self.patches: dict[str, str] = (
            dict(patches) if patches is not None else load_default_patches()
        )
        if extra_patches_path is not None:
            extra = json.loads(
                Path(extra_patches_path).read_text(encoding="utf-8")
            )
            self.patches.update(extra)

        # Precompile longest-first pattern if there are active non-identity patches
        active = {k: v for k, v in self.patches.items() if k != v}
        self._active_patches = active
        if active:
            escaped = sorted(active.keys(), key=len, reverse=True)
            self._pattern: re.Pattern[str] | None = re.compile(
                "|".join(re.escape(k) for k in escaped)
            )
        else:
            self._pattern = None

    def apply(self, text: str) -> str:
        """Apply configured pronunciation and tone patches to normalized text."""
        if not self._pattern:
            return text
        return self._pattern.sub(lambda m: self._active_patches[m.group(0)], text)
