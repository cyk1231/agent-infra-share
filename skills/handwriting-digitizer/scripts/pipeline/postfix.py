"""Apply learned postprocess rules to transcripts (deterministic fixes for known glyph confusions)."""
import argparse
import json
import re
from pathlib import Path

DEFAULT_RULES = Path(__file__).resolve().parent.parent / "profile" / "postprocess.json"


def load_rules(path: Path = DEFAULT_RULES) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def apply_rules(text: str, rules: list[dict]) -> str:
    for r in rules:
        text = re.sub(r["pattern"], r["replace"], text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--rules", type=Path, default=Path("profile/postprocess.json"))
    ap.add_argument("--out-dir", type=Path, default=None, help="default: overwrite in place")
    args = ap.parse_args()
    rules = json.loads(args.rules.read_text(encoding="utf-8"))
    for f in args.files:
        text = apply_rules(f.read_text(encoding="utf-8"), rules)
        dst = (args.out_dir / f.name) if args.out_dir else f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8")
        print(f"{f.name}: applied {len(rules)} rules -> {dst}")


if __name__ == "__main__":
    main()