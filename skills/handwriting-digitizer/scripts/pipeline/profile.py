"""Mine correction pairs into a handwriting profile: ledger, rules, glossary."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

DB = Path("profile/corrections.jsonl")
OUT = Path("profile")


def classify(ref: str, edited: str) -> str:
    both = ref + edited
    if re.search(r"\d", both):
        return "数字/编号"
    if re.search(r"[\u4e00-\u9fff]", both):
        return "汉字"
    if re.search(r"[=+\-\\^_{}()\[\]]", both):
        return "公式/符号"
    return "文字"


def load_pairs() -> list[dict]:
    pairs = []
    if not DB.exists():
        return pairs
    for line in DB.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        for p in rec["pairs"]:
            all_text = p["context_before"] + p["ref"] + p["edited"] + p["context_after"]
            if "校对说明" in all_text:
                continue
            if not p["ref"].strip() and not p["edited"].strip():
                continue
            pairs.append(
                {
                    "page": Path(rec["file"]).stem,
                    "type": classify(p["ref"], p["edited"]),
                    "ref": p["ref"],
                    "edited": p["edited"],
                    "context_before": p["context_before"][-12:],
                    "context_after": p["context_after"][:12],
                    "context": (p["context_before"][-12:] + "【" + p["context_after"][:12] + "】"),
                }
            )
    return pairs


def label_pair(p: dict) -> tuple[str, str]:
    """Re-attach one preceding char to short char-level replacements for readability."""
    r, e = p["ref"], p["edited"]
    if len(r) <= 2 and len(e) <= 2 and p["context_before"]:
        prev = p["context_before"][-1]
        return prev + r, prev + e
    return r, e


def build_rules(pairs: list[dict]) -> list[str]:
    """Derive generic rules from correction pairs; user-specific rules live in rules_extra.md."""
    rules = []
    labeled = [label_pair(p) for p in pairs]
    counts = Counter(
        x
        for x in labeled
        if x[0].strip() and x[1].strip() and x[0].strip() != x[1].strip()
    )
    top = [
        (r, e, c)
        for (r, e), c in counts.most_common(8)
        if c >= 2 and len(r) <= 6 and len(e) <= 6
    ]
    if top:
        pairs_txt = "；".join(f"「{r}」→「{e}」×{c}" for r, e, c in top)
        rules.append(f"高频修正对（左为识别值，右为正确值）：{pairs_txt}。")
    rules.append("数字、单位、公式符号逐字核对；看不清写 [?]，不要猜。")
    return rules


def build_postrules(pairs: list[dict]) -> list[dict]:
    """Generic rules only; user-specific postfix patterns live in postprocess_extra.json."""
    return []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    pairs = load_pairs()
    args.out.mkdir(parents=True, exist_ok=True)
    post = build_postrules(pairs)
    extra_post = args.out / "postprocess_extra.json"
    if extra_post.exists():
        post += json.loads(extra_post.read_text(encoding="utf-8"))
    (args.out / "postprocess.json").write_text(
        json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    rules = build_rules(pairs)
    extra_rules = ""
    extra_rules_path = args.out / "rules_extra.md"
    if extra_rules_path.exists():
        extra_rules = "\n" + extra_rules_path.read_text(encoding="utf-8").strip() + "\n"
    (args.out / "handwriting_rules.md").write_text(
        "# 书写者画像（由校对自动积累，可人工增删）\n\n"
        + "\n".join(f"- {r}" for r in rules)
        + extra_rules,
        encoding="utf-8",
    )

    ledger = ["# 字迹校对台账", "", "| 页 | 类型 | 识别值 | 正确值 | 上下文 |", "|---|---|---|---|---|"]
    for p in pairs:
        ledger.append(
            f"| {p['page'][-4:]} | {p['type']} | `{p['ref']}` | `{p['edited']}` | {p['context']} |"
        )
    (args.out / "char_ledger.md").write_text("\n".join(ledger) + "\n", encoding="utf-8")

    tokens = set()
    for p in pairs:
        tokens.update(re.findall(r"[A-Za-z][A-Za-z0-9+#\-]*", p["edited"]))
        tokens.update(re.findall(r"~/[\w#\-]+", p["edited"]))
    (args.out / "glossary.json").write_text(
        json.dumps(sorted(tokens), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"profile: {len(pairs)} pairs, {len(rules)} rules -> {args.out}")


if __name__ == "__main__":
    main()