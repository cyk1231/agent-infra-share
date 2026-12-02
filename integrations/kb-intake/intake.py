"""One-click intake: handwritten PDFs and video transcripts -> structured personal KB inbox."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PY = sys.executable


def run(cmd: list[str], cwd: Path | None = None, allow_fail: bool = False) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 and not allow_fail:
        print("command failed:", " ".join(map(str, cmd)))
        print((p.stdout + p.stderr)[-1200:])
        raise SystemExit(1)
    return p


def slugify(text: str) -> str:
    text = re.sub(r"[\\/:*?\"<>|]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:40] or "note"


def note(title: str, type_: str, tags: list[str], source: str, body: str) -> str:
    today = time.strftime("%Y-%m-%d")
    tag_line = ", ".join(tags)
    return (
        "---\n"
        f"title: {title}\n"
        f"type: {type_}\n"
        f"created: {today}\n"
        f"updated: {today}\n"
        f"tags: [{tag_line}]\n"
        f"source: {source}\n"
        "aliases: []\n"
        "---\n\n"
        + body.strip()
        + "\n"
    )


def write_inbox(vault: Path, title: str, content: str, dry: bool) -> Path:
    inbox = vault / "00-收件箱"
    inbox.mkdir(parents=True, exist_ok=True)
    name = time.strftime("%Y%m%d-%H%M ") + slugify(title) + ".md"
    path = inbox / name
    if dry:
        print(f"[dry] {path}")
    else:
        path.write_text(content, encoding="utf-8")
        print(f"  -> {path}")
    return path


def page_selected(pages: str | None, n: int) -> bool:
    if not pages:
        return True
    for part in pages.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-", 1)
            if int(lo) <= n <= int(hi):
                return True
        elif part and int(part) == n:
            return True
    return False


def intake_pdf(pdf: Path, ws: Path, vault: Path, pages: str | None, with_glm: bool, force: bool, dry: bool) -> int:
    print(f"[pdf] {pdf}")
    if not dry:
        cmd = [PY, "-m", "pipeline.ingest", str(pdf)]
        if pages:
            cmd += ["--pages", pages]
        run(cmd, cwd=ws)
    manifest = json.loads((ws / "work/pages" / f"{pdf.stem}.json").read_text(encoding="utf-8"))
    count = 0
    for rec in manifest:
        page = rec["page"]
        if not page_selected(pages, page):
            continue
        stem = rec["file"][:-4]
        qwen = ws / "work/qwen" / f"{stem}.md"
        draft = ws / "work/drafts" / f"{stem}.md"
        if not qwen.exists() or force:
            if not dry:
                run([PY, "-m", "pipeline.recognize", str(ws / "work/pages" / rec["file"])], cwd=ws)
            else:
                print(f"[dry] recognize {stem}")
        if with_glm and (not draft.exists() or force):
            if not dry:
                run([PY, "-m", "pipeline.glm_chat", str(ws / "work/pages" / rec["file"])], cwd=ws)
        body_src = draft if draft.exists() else qwen
        body = body_src.read_text(encoding="utf-8") if body_src.exists() else f"<!-- 未找到转录：{stem} -->"
        title = f"手写{pdf.stem[:6]} p{page:03d}"[:16]
        content = note(
            title,
            "知识",
            ["话题/手写", "话题/来源/扫描"],
            f"file:///{pdf.as_posix()}#page={page}",
            body,
        )
        write_inbox(vault, title, content, dry)
        count += 1
    return count


def intake_video(bvid: str | None, transcript: Path | None, summary: Path | None, vault: Path, bili_skill: Path, dry: bool) -> int:
    title = f"视频 {bvid}" if bvid else "视频笔记"
    body = ""
    source = f"https://www.bilibili.com/video/{bvid}" if bvid else ""
    if transcript and transcript.exists():
        body = transcript.read_text(encoding="utf-8")
    elif bvid:
        work = Path("work") / bvid
        if not dry:
            run([PY, str(bili_skill / "scripts/bili_meta.py"), bvid, "--out", str(work), "--download-subs"])
            subs = sorted((work / "subtitles").glob(f"{bvid}.*.txt")) if (work / "subtitles").exists() else []
            if subs:
                body = subs[0].read_text(encoding="utf-8")
            else:
                run([PY, str(bili_skill / "scripts/prepare_audio.py"), bvid, "--out", str(work / "audio")])
                wav = work / "audio" / f"{bvid}.wav"
                out = work / "txt" / bvid
                qwen = run(["node", str(bili_skill / "scripts/transcribe_qwen.mjs"), str(wav), "--out", str(out)], allow_fail=True)
                if qwen.returncode != 0:
                    run([PY, str(bili_skill / "scripts/transcribe_local.py"), str(wav), "--out", str(out) + "_whisper"])
                    body = Path(str(out) + "_whisper.txt").read_text(encoding="utf-8")
                else:
                    body = Path(str(out) + ".txt").read_text(encoding="utf-8")
        else:
            print(f"[dry] transcribe {bvid}")
    if summary and summary.exists():
        body = summary.read_text(encoding="utf-8")
    if not body:
        print("no transcript available; pass --transcript-file")
        return 0
    content = note(title[:16], "知识", ["话题/视频", "话题/来源/B站"], source, body)
    write_inbox(vault, title, content, dry)
    return 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vault", type=Path, required=True, help="personal memory vault root")
    ap.add_argument("--hd-workspace", type=Path, default=None, help="handwriting workspace with pipeline/")
    ap.add_argument("--pdf", type=Path, action="append", default=[], help="handwritten PDF(s)")
    ap.add_argument("--pages", default=None, help="e.g. 1-3")
    ap.add_argument("--with-glm", action="store_true", help="also run GLM + reconciliation draft")
    ap.add_argument("--bvid", default=None)
    ap.add_argument("--transcript-file", type=Path, default=None)
    ap.add_argument("--summary-file", type=Path, default=None)
    ap.add_argument("--bili-skill", type=Path, default=Path("skills/bilibili-video-notes"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    args.vault.mkdir(parents=True, exist_ok=True)
    total = 0
    if args.pdf:
        if not args.hd_workspace:
            raise SystemExit("--hd-workspace is required with --pdf")
        for pdf in args.pdf:
            total += intake_pdf(pdf, args.hd_workspace, args.vault, args.pages, args.with_glm, args.force, args.dry_run)
    if args.bvid or args.transcript_file or args.summary_file:
        total += intake_video(args.bvid, args.transcript_file, args.summary_file, args.vault, args.bili_skill, args.dry_run)
    print(f"\nwrote {total} note(s) to {args.vault / '00-收件箱'}")
    print("next: tell your agent 整理一下, or use skills/personal-memory-protocol/assets/portable-prompt.md")


if __name__ == "__main__":
    main()
