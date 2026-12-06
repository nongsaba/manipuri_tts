"""Phase 3: Run inference with a trained Meitei Mayek VITS checkpoint."""

from __future__ import annotations

import argparse
from pathlib import Path

from manipuri_normalizer import ManipuriNormalizer


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize Manipuri speech using trained VITS.")
    parser.add_argument("--text", required=True, help="Input text (Meitei Mayek, Bengali, or Romanized).")
    parser.add_argument("--model-path", type=Path, required=True, help="Path to best_model.pth or checkpoint_*.pth.")
    parser.add_argument("--config-path", type=Path, required=True, help="Path to config.json in run directory.")
    parser.add_argument("--out-wav", type=Path, default=Path("output.wav"))
    parser.add_argument("--speaker", default=None, help="Speaker ID for multi-speaker models.")
    parser.add_argument("--romanized", action="store_true", help="Treat Latin input as Romanized Manipuri.")
    args = parser.parse_args()

    try:
        import torch
        from TTS.utils.synthesizer import Synthesizer
    except ImportError as exc:
        raise RuntimeError(
            "Inference requires Coqui TTS (`coqui-tts`). Install with: pip install coqui-tts"
        ) from exc

    normalizer = ManipuriNormalizer(romanized_manipuri=args.romanized)
    res = normalizer.normalize_and_validate(args.text, strict=True)
    print(f"Normalized Meitei Mayek: {res.text}")

    synthesizer = Synthesizer(
        tts_checkpoint=str(args.model_path),
        tts_config_path=str(args.config_path),
        use_cuda=torch.cuda.is_available(),
    )
    wav = synthesizer.tts(text=res.text, speaker_name=args.speaker)
    synthesizer.save_wav(wav=wav, path=str(args.out_wav))
    print(f"Saved audio to: {args.out_wav}")


if __name__ == "__main__":
    main()
