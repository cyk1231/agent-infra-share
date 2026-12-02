"""Assemble per-page drafts into one book-level draft with page anchors."""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", help="source stem, e.g. 毕设实验记录-测试手写笔记")
    ap.add_argument("--pages-dir", type=Path, default=Path("work/pages"))
    ap.add_argument("--drafts", type=Path, default=Path("work/drafts"))
    ap.add_argument("--out", type=Path, default=Path("work/books"))
    args = ap.parse_args()

    manifest = json.loads((args.pages_dir / f"{args.source}.json").read_text(encoding="utf-8"))
    parts = [
        f"<!-- 整本草稿：{args.source}。每页以 <!-- ===== 第N页 ===== --> 分隔；「对账」标记为待核对数字/编号。 -->",
        "",
        f"# {args.source}",
        "",
    ]
    missing = 0
    for rec in sorted(manifest, key=lambda r: r["page"]):
        page = rec["page"]
        draft = args.drafts / f"{rec['file'][:-4]}.md"
        parts.append(f"<!-- ===== 第{page}页 ===== -->")
        parts.append("")
        if draft.exists():
            text = draft.read_text(encoding="utf-8")
            text = "\n".join(
                ln for ln in text.splitlines() if not ln.startswith("<!-- 校对说明")
            ).strip()
            parts.append(text)
        else:
            missing += 1
            parts.append(f"<!-- 第{page}页 draft 缺失 -->")
        parts.append("")
    out = args.out / f"{args.source}.draft.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"{args.source}: {len(manifest)} pages ({missing} missing) -> {out}")


if __name__ == "__main__":
    main()