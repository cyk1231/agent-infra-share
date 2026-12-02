"""Batch pipeline: local transcript -> GLM transcript -> review draft (+ figures for vector pages)."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

PY = sys.executable


def run(cmd: list[str]) -> tuple[bool, str]:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pages-dir", type=Path, default=Path("work/pages"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--start", type=int, default=1, help="1-based index into the page list")
    ap.add_argument("--no-glm", action="store_true")
    args = ap.parse_args()

    records = []
    for manifest in sorted(args.pages_dir.glob("*.json")):
        if manifest.name.endswith(".figures.json"):
            continue
        records.extend(json.loads(manifest.read_text(encoding="utf-8")))
    records.sort(key=lambda r: (r["source"], r["page"]))
    records = records[args.start - 1 :]
    if args.limit:
        records = records[: args.limit]

    ok_glm = ok_qwen = ok_draft = 0
    glm_fail_streak = 0
    for rec in records:
        img = args.pages_dir / rec["file"]
        stem = img.stem
        print(f"== {stem} [{rec['ink_type']}]")
        if not (Path("work/qwen") / f"{stem}.md").exists():
            ok, out = run([PY, "-m", "pipeline.recognize", str(img), "--out", "work/qwen"])
            print("  local:", "ok" if ok else out[-300:])
            ok_qwen += ok
        if not args.no_glm and not (Path("work/glm_chat") / f"{stem}.md").exists():
            ok, out = run([PY, "-m", "pipeline.glm_chat", str(img), "--out", "work/glm_chat"])
            print("  glm:  ", "ok" if ok else out[-300:])
            ok_glm += ok
            glm_fail_streak = 0 if ok else glm_fail_streak + 1
            if glm_fail_streak >= 3:
                print("  !! GLM disabled for the rest of this run (repeated failures)")
                args.no_glm = True
        a = Path("work/qwen") / f"{stem}.md"
        b = Path("work/glm_chat") / f"{stem}.md"
        if a.exists() and b.exists() and rec["ink_type"] == "vector":
            fig_json = Path("work/assets") / f"{stem}.figures.json"
            if not fig_json.exists():
                ok, out = run([PY, "-m", "pipeline.figures", str(img)])
                print("  figs: ", "ok" if ok else out[-300:])
            draft_cmd = [PY, "-m", "pipeline.draft", str(a), str(b)]
            if fig_json.exists():
                draft_cmd += ["--figures", str(fig_json)]
            ok, out = run(draft_cmd)
            print("  draft:", "ok" if ok else out[-300:])
            ok_draft += ok
        elif a.exists() and b.exists():
            ok, out = run([PY, "-m", "pipeline.draft", str(a), str(b)])
            print("  draft:", "ok" if ok else out[-300:])
            ok_draft += ok
        elif a.exists():
            dst = Path("work/drafts") / a.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                dst.write_text(
                    "<!-- GLM 对账未运行（额度或网络失败），本页暂无对账标记，校对时请对照原图。 -->\n\n"
                    + a.read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
                print("  draft: local-only (no GLM)")
            else:
                print("  draft: kept existing (no GLM)")
    print(f"\ndone: {len(records)} pages, local+{ok_qwen}, glm+{ok_glm}, drafts+{ok_draft}")


if __name__ == "__main__":
    main()