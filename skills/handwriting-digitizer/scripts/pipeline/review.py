"""Capture human corrections: snapshot transcripts, diff edits, append pairs to profile/corrections.jsonl."""
import argparse
import difflib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from rapidfuzz.distance import Levenshtein

SNAP_DIR = Path("work/review_snapshots")
DB = Path("profile/corrections.jsonl")


def cer_rate(ref: str, hyp: str) -> float:
    a = "".join(ref.split())
    b = "".join(hyp.split())
    return Levenshtein.distance(a, b) / max(1, len(a))


def latest_snapshot(md: Path) -> Path:
    d = SNAP_DIR / md.stem
    d.mkdir(parents=True, exist_ok=True)
    versions = sorted(d.glob("v*.md"))
    if versions:
        return versions[-1]
    snap = d / "v001.md"
    shutil.copy2(md, snap)
    return snap


def next_snapshot(md: Path) -> Path:
    d = SNAP_DIR / md.stem
    n = len(list(d.glob("v*.md"))) + 1
    snap = d / f"v{n:03d}.md"
    shutil.copy2(md, snap)
    return snap


def diff_pairs(ref: str, edited: str, limit: int = 200) -> list[dict]:
    pairs = []
    sm = difflib.SequenceMatcher(a=ref, b=edited, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        ctx = 12
        pairs.append(
            {
                "type": tag,
                "context_before": ref[max(0, i1 - ctx) : i1],
                "ref": ref[i1:i2],
                "edited": edited[j1:j2],
                "context_after": ref[i2 : i2 + ctx],
            }
        )
        if len(pairs) >= limit:
            break
    return pairs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args()
    DB.parent.mkdir(parents=True, exist_ok=True)
    captured = 0
    for md in args.files:
        snap = latest_snapshot(md)
        ref = snap.read_text(encoding="utf-8")
        edited = md.read_text(encoding="utf-8")
        if ref == edited:
            print(f"{md.name}: no edits since {snap.name}")
            continue
        pairs = diff_pairs(ref, edited)
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "file": str(md),
            "snapshot": str(snap),
            "cer_vs_snapshot": round(cer_rate(ref, edited), 4),
            "n_pairs": len(pairs),
            "pairs": pairs,
        }
        with DB.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        new = next_snapshot(md)
        captured += 1
        print(f"{md.name}: {len(pairs)} pairs -> {DB}; snapshot -> {new}")
    if captured:
        subprocess.run([sys.executable, "-m", "pipeline.profile"], check=False)


if __name__ == "__main__":
    main()