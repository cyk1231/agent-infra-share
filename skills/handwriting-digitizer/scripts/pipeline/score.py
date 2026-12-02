"""Compare a reference transcript against a prediction: CER, 1-NED, and error contexts."""
import argparse
import difflib
import re
from pathlib import Path

from rapidfuzz.distance import Levenshtein


def normalize(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"\s+", "", text)
    return text


def cer(ref: str, hyp: str) -> tuple[float, float]:
    dist = Levenshtein.distance(ref, hyp)
    return dist / max(1, len(ref)), 1 - dist / max(1, len(ref), len(hyp))


def error_contexts(ref: str, hyp: str, limit: int) -> list[str]:
    out = []
    sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        left = ref[max(0, i1 - 8) : i1]
        right = ref[i2 : i2 + 8]
        out.append(f"[{tag}] ...{left}<<{ref[i1:i2]}>>{right}... -> <<{hyp[j1:j2]}>>")
        if len(out) >= limit:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ref", type=Path)
    ap.add_argument("hyp", type=Path)
    ap.add_argument("--show", type=int, default=15)
    args = ap.parse_args()
    ref = normalize(args.ref.read_text(encoding="utf-8"))
    hyp = normalize(args.hyp.read_text(encoding="utf-8"))
    rate, ned = cer(ref, hyp)
    print(f"CER: {rate:.2%}   1-NED: {ned:.2%}   ref_chars={len(ref)} hyp_chars={len(hyp)}")
    for line in error_contexts(ref, hyp, args.show):
        print(line)


if __name__ == "__main__":
    main()