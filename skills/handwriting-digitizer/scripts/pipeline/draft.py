"""Build a single review draft from two transcripts, flagging numeric/ID disagreements inline."""
import argparse
import difflib
import json
import re
from pathlib import Path

from .review import SNAP_DIR

NUM_RE = re.compile(r"\d+(?:\.\d+)?")
ID_RE = re.compile(r"[~～]?\d{2,4}(?:-\d+)?#[^\s，。;；]*")


def norm(line: str) -> str:
    return re.sub(r"\s+", "", line)


def crit(text: str) -> tuple[set[str], set[str]]:
    nums = {
        n
        for n in NUM_RE.findall(text)
        if len(n.replace(".", "")) >= 2 or "." in n
    }
    ids = set(ID_RE.findall(text))
    return nums, ids


def compare(a_text: str, b_text: str) -> tuple[str, int]:
    a_lines = [ln for ln in a_text.splitlines() if ln.strip()]
    b_lines = [ln for ln in b_text.splitlines() if ln.strip()]
    b_crit = [crit(ln) for ln in b_lines]
    used: set[int] = set()
    flagged: dict[int, tuple[int, float]] = {}

    # Page-wide pairing by shared critical tokens first, similarity second.
    for i, la in enumerate(a_lines):
        na, ia = crit(la)
        if not na and not ia:
            continue
        best, best_score = None, 0.0
        for j, lb in enumerate(b_lines):
            if j in used:
                continue
            nb, ib = b_crit[j]
            shared = len(na & nb) + 2 * len(ia & ib)
            sim = difflib.SequenceMatcher(a=norm(la), b=norm(lb), autojunk=False).ratio()
            if sim < 0.5 and shared < 2:
                continue
            score = sim + 0.1 * shared
            if score > best_score:
                best, best_score = j, score
        if best is not None:
            used.add(best)
            flagged[i] = (best, best_score)

    a_all_n = set().union(*[crit(ln)[0] for ln in a_lines]) if a_lines else set()
    a_all_i = set().union(*[crit(ln)[1] for ln in a_lines]) if a_lines else set()

    n_flags = 0
    out: list[str] = []
    for i, la in enumerate(a_lines):
        if i in flagged:
            lb = b_lines[flagged[i][0]]
            na, ia = crit(la)
            nb, ib = b_crit[flagged[i][0]]
            if (na, ia) != (nb, ib):
                a_only = sorted(na - nb) + sorted(ia - ib)
                b_only_t = sorted(nb - na) + sorted(ib - ia)
                if a_only or b_only_t:
                    detail = f"本地 {', '.join(a_only) or '—'} / GLM {', '.join(b_only_t) or '—'}"
                else:
                    detail = f"本地“{norm(la)[:40]}” / GLM“{norm(lb)[:40]}”"
                out.append(f"{la} 【待确认：{detail}】")
                n_flags += 1
                continue
        out.append(la)

    b_only = [
        b_lines[j]
        for j in range(len(b_lines))
        if j not in used
        and (b_crit[j][0] or b_crit[j][1])
        and not (b_crit[j][0] <= a_all_n and b_crit[j][1] <= a_all_i)
    ]
    header = [
        "> 校对说明：带【待确认】的行是两引擎数字/编号不一致处，按原图核对后修改，并把该标记删掉；其余行通读即可。",
        "",
    ]
    tail = []
    if b_only:
        tail = [
            "",
            "> [参考] GLM 独有数字/编号行（本地可能漏识，供核对）：",
            *[f"> - {x.strip()[:80]}" for x in b_only],
        ]
    return "\n".join(header + out + tail), n_flags


def attach_figures(draft: str, figures_path: Path, assets_rel: str) -> str:
    figures = json.loads(figures_path.read_text(encoding="utf-8"))
    lines = draft.splitlines()
    used = 0
    out: list[str] = []
    for line in lines:
        if "[[FIGURE" in line and used < len(figures):
            fig = figures[used]
            used += 1
            desc = fig.get("desc", "手绘图")
            out.append(f"![{desc}]({assets_rel}/{fig['file']})")
            labels = fig.get("labels") or []
            cap = f"*图{used}：{desc}"
            if labels:
                cap += "。标注：" + "、".join(labels[:12])
            out.append(cap + "*")
        else:
            out.append(line)
    if used < len(figures):
        out += ["", "## 图示"]
        for fig in figures[used:]:
            used += 1
            desc = fig.get("desc", "手绘图")
            out.append(f"![{desc}]({assets_rel}/{fig['file']})")
            labels = fig.get("labels") or []
            cap = f"*图{used}：{desc}"
            if labels:
                cap += "。标注：" + "、".join(labels[:12])
            out.append(cap + "*")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("work/drafts"))
    ap.add_argument("--figures", type=Path, default=None)
    args = ap.parse_args()
    draft, n_flags = compare(
        args.a.read_text(encoding="utf-8"), args.b.read_text(encoding="utf-8")
    )
    if args.figures:
        draft = attach_figures(draft, args.figures, "../assets")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / args.a.name
    out.write_text(draft, encoding="utf-8")
    snap = SNAP_DIR / args.a.stem
    snap.mkdir(parents=True, exist_ok=True)
    if not list(snap.glob("v*.md")):
        (snap / "v001.md").write_text(draft, encoding="utf-8")
    print(f"{out.name}: {n_flags} flags -> {out}")


if __name__ == "__main__":
    main()