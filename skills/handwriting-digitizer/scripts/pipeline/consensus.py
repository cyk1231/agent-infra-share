"""Compare two transcripts of the same page; surface numeric/ID disagreements for review."""
import argparse
import difflib
import re
from pathlib import Path

NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def normalize_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", "", line)
        line = line.strip("|-")
        if line:
            lines.append(line)
    return lines


def number_contexts(text: str) -> list[tuple[str, str]]:
    out = []
    for m in NUM_RE.finditer(text):
        ctx = text[max(0, m.start() - 8) : m.end() + 8].replace("\n", " ")
        out.append((m.group(0), ctx))
    return out


def compare_numbers(a: str, b: str) -> tuple[list[str], list[str]]:
    ca, cb = number_contexts(a), number_contexts(b)
    na = [n for n, _ in ca]
    nb = [n for n, _ in cb]
    only_a, only_b = [], []
    sm = difflib.SequenceMatcher(a=na, b=nb, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for n, ctx in ca[i1:i2]:
            only_a.append(f"{n:<10} | {ctx}")
        for n, ctx in cb[j1:j2]:
            only_b.append(f"{n:<10} | {ctx}")
    return only_a, only_b


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("a", type=Path, help="transcript A (e.g. local engine)")
    ap.add_argument("b", type=Path, help="transcript B (e.g. cloud engine)")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    ta = args.a.read_text(encoding="utf-8")
    tb = args.b.read_text(encoding="utf-8")
    only_a, only_b = compare_numbers(ta, tb)

    la, lb = normalize_lines(ta), normalize_lines(tb)
    line_diff = list(
        difflib.unified_diff(la, lb, fromfile=f"A:{args.a.name}", tofile=f"B:{args.b.name}", n=0, lineterm="")
    )

    parts = [
        f"# 对账: {args.a.stem}",
        "",
        f"A = {args.a.name}",
        f"B = {args.b.name}",
        "",
        f"## 数字/编号差异（A 侧 {len(only_a)} 处，B 侧 {len(only_b)} 处）",
        "",
        "### 仅 A 出现",
        *([f"- {x}" for x in only_a] or ["- 无"]),
        "",
        "### 仅 B 出现",
        *([f"- {x}" for x in only_b] or ["- 无"]),
        "",
        "## 行级差异",
        "```diff",
        *line_diff[:400],
        "```",
        "",
    ]
    report = "\n".join(parts)
    out = args.out or Path("work/review") / f"{args.a.stem}.diff.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"{args.a.stem}: A-only {len(only_a)} numbers, B-only {len(only_b)} -> {out}")


if __name__ == "__main__":
    main()