"""Phase 2: Print a health summary report for a prepared VITS dataset."""

from __future__ import annotations

import argparse
import csv
import wave
from collections import Counter
from pathlib import Path

from manipuri_normalizer.validator import MEITEI_BASE_LETTERS, MEITEI_LONSUM


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a prepared Manipuri VITS dataset.")
    parser.add_argument("dataset_dir", type=Path, help="Directory created by prepare_dataset.py.")
    args = parser.parse_args()

    meta_all = args.dataset_dir / "metadata_all.csv"
    if not meta_all.exists():
        raise FileNotFoundError(f"metadata_all.csv not found in {args.dataset_dir}")

    durations: list[float] = []
    speaker_counts: Counter[str] = Counter()
    char_counts: Counter[str] = Counter()

    with meta_all.open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="|"):
            if len(row) < 3:
                continue
            rel_wav, spk, text = row[0], row[1], row[2]
            wav_path = args.dataset_dir / rel_wav
            if wav_path.exists():
                with wave.open(str(wav_path), "rb") as wf:
                    durations.append(wf.getnframes() / wf.getframerate())
            speaker_counts[spk] += 1
            char_counts.update(text)

    total_sec = sum(durations)
    print(f"=== Dataset Health Report: {args.dataset_dir} ===")
    print(f"Total valid clips : {len(durations)}")
    print(f"Total duration    : {total_sec / 60:.2f} mins ({total_sec / 3600:.2f} hrs)")
    if durations:
        print(f"Min / Avg / Max   : {min(durations):.2f}s / {total_sec / len(durations):.2f}s / {max(durations):.2f}s")
    print(f"Speakers ({len(speaker_counts)}): {dict(speaker_counts)}")

    expected = MEITEI_BASE_LETTERS | MEITEI_LONSUM
    missing = sorted(c for c in expected if char_counts[c] == 0)
    print(f"Meitei letter coverage: {len(expected) - len(missing)}/{len(expected)}")
    if missing:
        print(f"Missing letters   : {' '.join(missing)}")

    quarantine_path = args.dataset_dir / "quarantine.tsv"
    if quarantine_path.exists():
        reasons: Counter[str] = Counter()
        with quarantine_path.open(encoding="utf-8") as f:
            reader = csv.reader(f, delimiter="\t")
            next(reader, None)  # skip header
            for row in reader:
                if len(row) >= 2:
                    reasons[row[1].split(" ")[0]] += 1
        print(f"Quarantined items : {sum(reasons.values())} -> {dict(reasons)}")


if __name__ == "__main__":
    main()
