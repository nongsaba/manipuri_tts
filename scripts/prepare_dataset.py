"""Phase 2: Prepare VITS-ready Manipuri TTS datasets from local folders or Hugging Face."""

from __future__ import annotations

import argparse
import csv
import math
import random
import struct
import wave
from collections import defaultdict
from pathlib import Path

from manipuri_normalizer import ManipuriNormalizer

TARGET_SR = 22050
MIN_DUR_SEC = 1.5
MAX_DUR_SEC = 12.0
SILENCE_PAD_SEC = 0.20
TARGET_RMS_DBFS = -20.0


def _read_wav_mono_22k(path: Path) -> tuple[list[int], int]:
    """Read a 16-bit PCM WAV file; convert stereo->mono and resample if needed."""
    with wave.open(str(path), "rb") as wf:
        nch = wf.getnchannels()
        sr = wf.getframerate()
        sw = wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())

    if sw != 2:
        raise ValueError(f"Unsupported sample width {sw} bytes in {path}")

    total_samples = len(frames) // 2
    samples = list(struct.unpack(f"<{total_samples}h", frames))

    if nch == 2:
        samples = [(samples[i] + samples[i + 1]) // 2 for i in range(0, len(samples), 2)]
    elif nch != 1:
        raise ValueError(f"Unsupported channel count {nch} in {path}")

    if sr != TARGET_SR:
        # Linear interpolation resampling fallback (no external deps required)
        ratio = TARGET_SR / sr
        new_len = int(len(samples) * ratio)
        resampled: list[int] = []
        for i in range(new_len):
            pos = i / ratio
            idx = int(pos)
            frac = pos - idx
            s0 = samples[idx]
            s1 = samples[min(idx + 1, len(samples) - 1)]
            resampled.append(int(s0 + frac * (s1 - s0)))
        samples = resampled

    return samples, TARGET_SR


def _trim_silence(samples: list[int], sr: int, threshold: int = 300) -> list[int]:
    """Trim leading and trailing silence while preserving SILENCE_PAD_SEC padding."""
    if not samples:
        return samples
    start = 0
    end = len(samples) - 1
    while start < len(samples) and abs(samples[start]) < threshold:
        start += 1
    while end > start and abs(samples[end]) < threshold:
        end -= 1
    if start >= end:
        return []
    pad = int(SILENCE_PAD_SEC * sr)
    return samples[max(0, start - pad) : min(len(samples), end + pad + 1)]


def _normalize_rms(samples: list[int], target_dbfs: float = TARGET_RMS_DBFS) -> list[int]:
    """Normalize loudness to target RMS dBFS without clipping."""
    if not samples:
        return samples
    mean_sq = sum(s * s for s in samples) / len(samples)
    rms = math.sqrt(mean_sq) / 32768.0
    if rms < 1e-6:
        return []
    target_rms = 10 ** (target_dbfs / 20.0)
    gain = target_rms / rms
    peak = max(abs(s) for s in samples)
    max_gain = 31000.0 / max(peak, 1)
    gain = min(gain, max_gain)
    return [max(-32767, min(32767, int(s * gain))) for s in samples]


def _write_wav(path: Path, samples: list[int], sr: int = TARGET_SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def _process_clip(
    samples: list[int],
    sr: int,
    out_wav: Path,
    min_dur: float,
    max_dur: float,
) -> tuple[bool, str, float]:
    """Trim, normalize, duration-check, and write WAV."""
    trimmed = _trim_silence(samples, sr)
    if not trimmed:
        return False, "silent_audio", 0.0
    dur = len(trimmed) / sr
    if dur < min_dur:
        return False, f"too_short ({dur:.2f}s)", dur
    if dur > max_dur:
        return False, f"too_long ({dur:.2f}s)", dur
    normed = _normalize_rms(trimmed)
    if not normed:
        return False, "near_silent", dur
    _write_wav(out_wav, normed, sr)
    return True, "ok", dur


def _ingest_local(
    local_dir: Path,
    speaker_id: str,
    normalizer: ManipuriNormalizer,
    out_dir: Path,
    min_dur: float,
    max_dur: float,
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Ingest a local dataset directory with metadata.csv + wavs_22k/ or wavs/."""
    meta_path = local_dir / "metadata.csv"
    if not meta_path.exists():
        raise FileNotFoundError(f"metadata.csv not found in {local_dir}")

    wav_dir = local_dir / "wavs_22k"
    if not wav_dir.exists():
        wav_dir = local_dir / "wavs"
    if not wav_dir.exists():
        raise FileNotFoundError(f"Neither wavs_22k/ nor wavs/ found in {local_dir}")

    valid_rows: list[tuple[str, str, str]] = []
    quarantine_rows: list[tuple[str, str, str]] = []

    with meta_path.open(encoding="utf-8") as f:
        for idx, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 2:
                quarantine_rows.append((f"line_{idx}", "malformed_row", line))
                continue

            clip_rel = parts[0].strip()
            raw_text = parts[-1].strip()
            spk = speaker_id

            res = normalizer.normalize_and_validate(raw_text, strict=False)
            if not res.is_valid or not res.text:
                reason = f"invalid_chars:{''.join(res.invalid_chars)}" if res.invalid_chars else "empty_text"
                quarantine_rows.append((clip_rel, reason, raw_text))
                continue

            src_wav = local_dir / clip_rel
            if not src_wav.exists():
                src_wav = wav_dir / Path(clip_rel).name
            if not src_wav.exists():
                quarantine_rows.append((clip_rel, "missing_audio", raw_text))
                continue

            try:
                samples, sr = _read_wav_mono_22k(src_wav)
            except Exception as exc:
                quarantine_rows.append((clip_rel, f"audio_read_error:{exc}", raw_text))
                continue

            rel_out = f"wavs/{spk}/{src_wav.stem}.wav"
            ok, reason, _ = _process_clip(samples, sr, out_dir / rel_out, min_dur, max_dur)
            if not ok:
                quarantine_rows.append((clip_rel, reason, raw_text))
                continue

            valid_rows.append((rel_out, spk, res.text))

    return valid_rows, quarantine_rows


def _ingest_hf(
    hf_dataset: str,
    hf_config: str | None,
    hf_split: str,
    audio_col: str,
    text_col: str,
    speaker_col: str | None,
    default_speaker: str,
    normalizer: ManipuriNormalizer,
    out_dir: Path,
    min_dur: float,
    max_dur: float,
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Ingest a Hugging Face audio dataset into VITS format."""
    try:
        from datasets import Audio, load_dataset
    except ImportError as exc:
        raise RuntimeError(
            "Hugging Face ingestion requires `datasets` and `soundfile`. "
            "Install with: pip install datasets soundfile"
        ) from exc

    ds = load_dataset(hf_dataset, hf_config, split=hf_split)
    ds = ds.cast_column(audio_col, Audio(sampling_rate=TARGET_SR))

    valid_rows: list[tuple[str, str, str]] = []
    quarantine_rows: list[tuple[str, str, str]] = []

    for idx, row in enumerate(ds):
        raw_text = str(row[text_col]).strip()
        spk = str(row[speaker_col]).strip() if speaker_col and speaker_col in row else default_speaker
        clip_id = f"hf_{spk}_{idx:06d}"

        res = normalizer.normalize_and_validate(raw_text, strict=False)
        if not res.is_valid or not res.text:
            reason = f"invalid_chars:{''.join(res.invalid_chars)}" if res.invalid_chars else "empty_text"
            quarantine_rows.append((clip_id, reason, raw_text))
            continue

        arr = row[audio_col]["array"]
        if getattr(arr, "ndim", 1) == 2:
            # Handle (channels, samples) or (samples, channels)
            arr = arr.mean(axis=0 if arr.shape[0] <= 2 else 1)
        sr = int(row[audio_col]["sampling_rate"])
        samples = [max(-32767, min(32767, int(float(x) * 32767.0))) for x in arr]

        rel_out = f"wavs/{spk}/{clip_id}.wav"
        ok, reason, _ = _process_clip(samples, sr, out_dir / rel_out, min_dur, max_dur)
        if not ok:
            quarantine_rows.append((clip_id, reason, raw_text))
            continue

        valid_rows.append((rel_out, spk, res.text))

    return valid_rows, quarantine_rows


def _write_manifests(
    rows: list[tuple[str, str, str]],
    quarantine: list[tuple[str, str, str]],
    out_dir: Path,
    val_ratio: float = 0.05,
    seed: int = 42,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    by_speaker: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for row in rows:
        by_speaker[row[1]].append(row)

    train_rows: list[tuple[str, str, str]] = []
    val_rows: list[tuple[str, str, str]] = []
    for spk_rows in by_speaker.values():
        rng.shuffle(spk_rows)
        n_val = max(1, int(len(spk_rows) * val_ratio)) if len(spk_rows) > 5 else 0
        val_rows.extend(spk_rows[:n_val])
        train_rows.extend(spk_rows[n_val:])

    for fname, subset in [
        ("metadata_all.csv", rows),
        ("metadata_train.csv", train_rows),
        ("metadata_val.csv", val_rows),
    ]:
        with (out_dir / fname).open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter="|")
            writer.writerows(subset)

    with (out_dir / "quarantine.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["clip_id", "reason", "raw_text"])
        writer.writerows(quarantine)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Phase 2 Manipuri VITS dataset.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for processed dataset.")
    parser.add_argument("--local-dir", type=Path, help="Local dataset dir containing metadata.csv and wavs/.")
    parser.add_argument("--speaker-id", default="spk_local", help="Default speaker ID for local dataset.")
    parser.add_argument("--hf-dataset", help="Hugging Face dataset repo ID.")
    parser.add_argument("--hf-config", default=None, help="Hugging Face dataset config name.")
    parser.add_argument("--hf-split", default="train", help="Hugging Face dataset split.")
    parser.add_argument("--audio-col", default="audio", help="Audio column name in HF dataset.")
    parser.add_argument("--text-col", default="text", help="Text column name in HF dataset.")
    parser.add_argument("--speaker-col", default=None, help="Optional speaker column in HF dataset.")
    parser.add_argument("--min-dur", type=float, default=MIN_DUR_SEC)
    parser.add_argument("--max-dur", type=float, default=MAX_DUR_SEC)
    parser.add_argument("--val-ratio", type=float, default=0.05)
    args = parser.parse_args()

    if not args.local_dir and not args.hf_dataset:
        parser.error("Provide at least one of --local-dir or --hf-dataset.")

    normalizer = ManipuriNormalizer()
    all_valid: list[tuple[str, str, str]] = []
    all_quarantine: list[tuple[str, str, str]] = []

    if args.local_dir:
        v, q = _ingest_local(
            args.local_dir, args.speaker_id, normalizer, args.out_dir, args.min_dur, args.max_dur
        )
        all_valid.extend(v)
        all_quarantine.extend(q)

    if args.hf_dataset:
        v, q = _ingest_hf(
            args.hf_dataset,
            args.hf_config,
            args.hf_split,
            args.audio_col,
            args.text_col,
            args.speaker_col,
            args.speaker_id,
            normalizer,
            args.out_dir,
            args.min_dur,
            args.max_dur,
        )
        all_valid.extend(v)
        all_quarantine.extend(q)

    _write_manifests(all_valid, all_quarantine, args.out_dir, val_ratio=args.val_ratio)
    print(f"Done! Valid clips: {len(all_valid)} | Quarantined: {len(all_quarantine)}")
    print(f"Output written to: {args.out_dir}")


if __name__ == "__main__":
    main()
