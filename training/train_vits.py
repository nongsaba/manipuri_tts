"""Phase 3: Train a monolingual Meitei Mayek VITS model (single or multi-speaker)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from manipuri_normalizer.validator import (
    ALLOWED_PUNCTUATION,
    MEITEI_BASE_LETTERS,
    MEITEI_LONSUM,
    MEITEI_MODIFIERS,
)


def meitei_formatter(root_path: str, meta_file: str, **kwargs) -> list[dict]:
    """Coqui TTS formatter for `wav_rel|speaker_id|normalized_meitei_text`."""
    items: list[dict] = []
    meta_path = Path(root_path) / meta_file
    with meta_path.open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="|"):
            if len(row) < 3:
                continue
            rel_wav, speaker_id, text = row[0].strip(), row[1].strip(), row[2].strip()
            wav_path = str(Path(root_path) / rel_wav)
            items.append(
                {
                    "text": text,
                    "audio_file": wav_path,
                    "speaker_name": speaker_id,
                    "root_path": root_path,
                }
            )
    return items


def count_speakers(meta_path: Path) -> int:
    speakers: set[str] = set()
    with meta_path.open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="|"):
            if len(row) >= 2:
                speakers.add(row[1].strip())
    return len(speakers)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Meitei Mayek VITS model.")
    parser.add_argument("--dataset-dir", type=Path, required=True, help="Prepared Phase 2 dataset dir.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory for logs and checkpoints (use Google Drive on Colab).")
    parser.add_argument("--epochs", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--eval-batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--save-step", type=int, default=1000)
    parser.add_argument("--mixed-precision", action="store_true", default=True)
    parser.add_argument("--restore-path", type=str, default="", help="Checkpoint path for Stage 2 fine-tuning.")
    parser.add_argument("--continue-path", type=str, default="", help="Run directory to resume interrupted training.")
    parser.add_argument("--filter-speaker", type=str, default="", help="Optional: train/fine-tune on a single speaker ID only (e.g. '0' or '1').")
    args = parser.parse_args()

    try:
        from trainer import Trainer, TrainerArgs
        from TTS.tts.configs.shared_configs import BaseDatasetConfig, CharactersConfig
        from TTS.tts.configs.vits_config import VitsConfig
        from TTS.tts.datasets import load_tts_samples
        from TTS.tts.models.vits import Vits, VitsArgs
        try:
            from TTS.tts.models.vits import VitsAudioConfig as AudioConfigCls
        except ImportError:
            try:
                from TTS.tts.configs.vits_config import VitsAudioConfig as AudioConfigCls
            except ImportError:
                try:
                    from TTS.config.shared_configs import BaseAudioConfig as AudioConfigCls
                except ImportError:
                    from TTS.tts.configs.shared_configs import BaseAudioConfig as AudioConfigCls
        from TTS.tts.utils.speakers import SpeakerManager
        from TTS.tts.utils.text.tokenizer import TTSTokenizer
        from TTS.utils.audio import AudioProcessor
    except ImportError as exc:
        raise RuntimeError(
            "Training requires Coqui TTS (`coqui-tts`). Install with: pip install coqui-tts"
        ) from exc

    train_meta = args.dataset_dir / "metadata_train.csv"
    val_meta = args.dataset_dir / "metadata_val.csv"
    if not train_meta.exists():
        raise FileNotFoundError(f"metadata_train.csv not found in {args.dataset_dir}")

    num_speakers = 1 if args.filter_speaker else count_speakers(train_meta)
    use_multi_speaker = num_speakers > 1

    # Exact canonical Meitei Mayek vocabulary locked to Phase 1 validator
    characters_str = "".join(sorted(MEITEI_BASE_LETTERS | MEITEI_LONSUM | MEITEI_MODIFIERS))
    punctuations_str = "".join(sorted(ALLOWED_PUNCTUATION - {" "}))

    dataset_config = BaseDatasetConfig(
        formatter="meitei_formatter",
        meta_file_train="metadata_train.csv",
        meta_file_val="metadata_val.csv" if val_meta.exists() else "",
        path=str(args.dataset_dir),
        language="mni",
    )

    audio_config = AudioConfigCls(
        sample_rate=22050,
        win_length=1024,
        hop_length=256,
        num_mels=80,
        mel_fmin=0,
        mel_fmax=None,
    )

    model_args = VitsArgs(
        use_speaker_embedding=use_multi_speaker,
    )

    characters_config = CharactersConfig(
        characters_class="TTS.tts.utils.text.characters.Graphemes",
        pad="<PAD>",
        eos="<EOS>",
        bos="<BOS>",
        blank="<BLNK>",
        characters=characters_str,
        punctuations=punctuations_str,
        is_unique=True,
        is_sorted=True,
    )

    config = VitsConfig(
        audio=audio_config,
        model_args=model_args,
        run_name="manipuri_vits_meitei",
        batch_size=args.batch_size,
        eval_batch_size=args.eval_batch_size,
        num_loader_workers=2,
        num_eval_loader_workers=2,
        run_eval=val_meta.exists(),
        test_delay_epochs=-1,
        epochs=args.epochs,
        save_step=args.save_step,
        print_step=50,
        mixed_precision=args.mixed_precision,
        lr_gen=args.lr,
        lr_disc=args.lr,
        text_cleaner=None,  # Already normalized by Phase 1 ManipuriNormalizer
        use_phonemes=False,
        characters=characters_config,
        use_speaker_embedding=use_multi_speaker,
        num_speakers=num_speakers if use_multi_speaker else 0,
        output_path=str(args.output_dir),
        datasets=[dataset_config],
    )

    if hasattr(AudioProcessor, "init_from_config"):
        ap = AudioProcessor.init_from_config(config)
    else:
        import inspect

        params = set(inspect.signature(AudioProcessor.__init__).parameters) - {"self"}
        if "config" in params:
            ap = AudioProcessor(config=config.audio)
        else:
            audio_kwargs = {k: v for k, v in config.audio.to_dict().items() if k in params}
            ap = AudioProcessor(**audio_kwargs)
    tokenizer, config = TTSTokenizer.init_from_config(config)

    try:
        train_samples, eval_samples = load_tts_samples(
            config,
            eval_split=val_meta.exists(),
            formatter=meitei_formatter,
        )
    except TypeError:
        train_samples, eval_samples = load_tts_samples(
            dataset_config,
            eval_split=val_meta.exists(),
            formatter=meitei_formatter,
        )

    if args.filter_speaker:
        train_samples = [s for s in train_samples if s["speaker_name"] == args.filter_speaker]
        eval_samples = [s for s in eval_samples if s["speaker_name"] == args.filter_speaker]
        print(f"Filtered to speaker '{args.filter_speaker}': {len(train_samples)} train / {len(eval_samples)} val")

    speaker_manager = None
    if use_multi_speaker:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        speakers_file = str(args.output_dir / "speakers.json")
        speaker_manager = SpeakerManager()
        speaker_manager.set_ids_from_data(train_samples + eval_samples, parse_key="speaker_name")
        speaker_manager.save_ids_to_file(speakers_file)
        config.num_speakers = speaker_manager.num_speakers
        config.speakers_file = speakers_file
        if hasattr(config.model_args, "num_speakers"):
            config.model_args.num_speakers = speaker_manager.num_speakers
        if hasattr(config.model_args, "speakers_file"):
            config.model_args.speakers_file = speakers_file

    model = Vits(config, ap, tokenizer, speaker_manager=speaker_manager)

    trainer_args = TrainerArgs(
        restore_path=args.restore_path,
        continue_path=args.continue_path,
    )
    trainer = Trainer(
        trainer_args,
        config,
        output_path=str(args.output_dir),
        model=model,
        train_samples=train_samples,
        eval_samples=eval_samples,
    )
    trainer.fit()


if __name__ == "__main__":
    main()
