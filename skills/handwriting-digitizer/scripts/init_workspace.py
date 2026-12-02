"""Initialize a handwriting-digitizer workspace: copy pipeline package, create dirs and templates."""
import argparse
import shutil
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent
ASSETS = SKILL_ROOT.parent / "assets" / "workspace"

DIRS = [
    "inbox",
    "work/pages",
    "work/qwen",
    "work/glm_chat",
    "work/assets",
    "work/drafts",
    "work/books",
    "work/review",
    "work/review_snapshots",
    "profile",
    "calibration",
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    ws = args.workspace.resolve()
    ws.mkdir(parents=True, exist_ok=True)

    dst = ws / "pipeline"
    if dst.exists():
        if not args.force:
            print("pipeline/ already exists; use --force to overwrite")
            return
        shutil.rmtree(dst)
    shutil.copytree(SKILL_ROOT / "pipeline", dst, ignore=shutil.ignore_patterns("__pycache__"))

    for d in DIRS:
        (ws / d).mkdir(parents=True, exist_ok=True)

    for name in (".env.example",):
        src = ASSETS / name
        if src.exists():
            shutil.copy2(src, ws / name)
    env = ws / ".env"
    if not env.exists():
        env.write_text(
            "GLM_API_KEY=\n"
            "GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4\n"
            "LMSTUDIO_BASE=http://localhost:1234/v1\n",
            encoding="utf-8",
        )
    rules = ws / "profile" / "rules_extra.md"
    if not rules.exists():
        rules.write_text("", encoding="utf-8")
    post = ws / "profile" / "postprocess_extra.json"
    if not post.exists():
        post.write_text("[]\n", encoding="utf-8")
    shutil.copy2(SKILL_ROOT / "requirements.txt", ws / "requirements.txt")
    print(f"workspace ready: {ws}")
    print("next: uv venv .venv && uv pip install -r requirements.txt")


if __name__ == "__main__":
    main()