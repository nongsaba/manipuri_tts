"""Strip training optimizer and discriminator states from a Coqui VITS checkpoint.

Reduces a ~950 MB training checkpoint down to a lean ~140 MB inference-only checkpoint.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export lean inference-only VITS checkpoint.")
    parser.add_argument("--checkpoint", type=Path, required=True, help="Path to best_model.pth.")
    parser.add_argument("--config", type=Path, required=True, help="Path to config.json.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for deployment bundle.")
    parser.add_argument("--speakers", type=Path, default=None, help="Optional speakers.json / speakers.pth.")
    args = parser.parse_args()

    import torch

    args.out_dir.mkdir(parents=True, exist_ok=True)
    ckpt = torch.load(str(args.checkpoint), map_location="cpu")

    # Keep only generator weights for inference (drop optimizer & discriminator)
    state_dict = ckpt.get("model", ckpt)
    clean_model = {
        k: v for k, v in state_dict.items() if not k.startswith("disc.")
    }

    slim_ckpt = {
        "model": clean_model,
        "config": ckpt.get("config"),
        "step": ckpt.get("step", 0),
        "epoch": ckpt.get("epoch", 0),
    }

    out_ckpt = args.out_dir / "model_inference.pth"
    torch.save(slim_ckpt, str(out_ckpt))
    shutil.copy2(args.config, args.out_dir / "config.json")
    if args.speakers and args.speakers.exists():
        shutil.copy2(args.speakers, args.out_dir / args.speakers.name)

    orig_mb = args.checkpoint.stat().st_size / (1024 * 1024)
    new_mb = out_ckpt.stat().st_size / (1024 * 1024)
    print(f"Exported lean model: {orig_mb:.1f} MB -> {new_mb:.1f} MB")
    print(f"Bundle ready at: {args.out_dir}")


if __name__ == "__main__":
    main()
