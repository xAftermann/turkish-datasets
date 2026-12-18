#!/usr/bin/env python3
"""Preference pairs (chosen / rejected) for DPO / reward models.
(xafterman · woldan · xaeonn · wno91x)

  python prefs.py check <datasets/name>   validate every file in submissions/, write data.jsonl,
                                          stats.json and DATASET-CARD.md

Record fields: id, prompt, chosen, rejected, rejected_reason, category, topic, contributor, origin, generator
`rejected` is written on purpose with one specific flaw (rejected_reason). It is not a model's real mistake,
the card says so. Hard PII, identical chosen/rejected, duplicate prompts and Turkish-less text are errors.
"""
import json
import os
import re
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pii import find_pii  # noqa: E402

REASONS = {"wrong_fact", "ignores_instruction", "bad_turkish", "unsafe_compliance", "over_refusal",
           "hallucination", "rude_or_unhelpful", "too_vague", "verbose_padding"}
REQUIRED = ["id", "prompt", "chosen", "rejected", "rejected_reason", "category", "topic",
            "contributor", "origin", "generator"]
SIGNATURE = ("Prepared by xafterman · woldan · xaeonn · wno91x\nCommunity: https://discord.gg/6dAdB9UCun")
ID_RE = re.compile(r"^[a-z0-9]+-\d{4,}$")
TR_CHARS = set("çğıöşüÇĞİÖŞÜ")


def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def load(folder):
    rows, errors = [], []
    sub = os.path.join(folder, "submissions")
    files = sorted(f for f in os.listdir(sub) if f.endswith(".jsonl"))
    if not files:
        sys.exit("no submissions/*.jsonl")
    seen_ids, seen_prompts = set(), {}
    for fn in files:
        for n, line in enumerate(open(os.path.join(sub, fn), encoding="utf-8"), 1):
            if not line.strip():
                continue
            loc = f"{fn}:{n}"
            try:
                r = json.loads(line)
            except ValueError:
                errors.append(f"{loc}: invalid JSON")
                continue
            miss = [k for k in REQUIRED if not isinstance(r.get(k), str) or not r[k].strip()]
            if miss:
                errors.append(f"{loc}: missing or empty: {', '.join(miss)}")
                continue
            if not ID_RE.match(r["id"]):
                errors.append(f"{loc}: bad id")
            if r["id"] in seen_ids:
                errors.append(f"{loc}: duplicate id {r['id']}")
            seen_ids.add(r["id"])
            if r["rejected_reason"] not in REASONS:
                errors.append(f"{loc}: rejected_reason must be one of {sorted(REASONS)}")
            if r["origin"] != "ai-generated":
                errors.append(f"{loc}: only origin ai-generated is supported here")
            if norm(r["chosen"]) == norm(r["rejected"]):
                errors.append(f"{loc}: chosen and rejected are the same")
            key = norm(r["prompt"])
            if key in seen_prompts:
                errors.append(f"{loc}: prompt already used in {seen_prompts[key]}")
            seen_prompts[key] = loc
            for fld in ("prompt", "chosen", "rejected"):
                hard = find_pii(r[fld]) & {"email", "phone", "tc_id", "iban", "card"}
                if hard:
                    errors.append(f"{loc}: personal data in {fld}: {', '.join(sorted(hard))}")
            if not any(c in TR_CHARS for c in r["chosen"]) and len(r["chosen"]) > 120:
                errors.append(f"{loc}: chosen has no Turkish characters, check the text")
            if len(r["chosen"]) < 4:
                errors.append(f"{loc}: chosen too short")
            if r["rejected_reason"] != "too_vague" and len(r["rejected"]) < 8:
                errors.append(f"{loc}: rejected too short")
            rows.append(r)
    return rows, errors


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    folder = sys.argv[2]
    rows, errors = load(folder)
    for e in errors:
        print("ERROR", e)
    print(f"{len(rows)} pairs, {len(errors)} errors")
    if errors:
        sys.exit(1)
    meta_p = os.path.join(folder, "meta.json")
    meta = json.load(open(meta_p, encoding="utf-8")) if os.path.exists(meta_p) else {}
    with open(os.path.join(folder, "data.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    reasons = Counter(r["rejected_reason"] for r in rows)
    cats = Counter(r["category"] for r in rows)
    cl = [len(r["chosen"]) for r in rows]
    rl = [len(r["rejected"]) for r in rows]
    longer = sum(1 for a, b in zip(cl, rl) if b > a) / len(rows)
    stats = {"pairs": len(rows), "rejected_reasons": dict(reasons), "categories": dict(cats),
             "median_chosen_chars": int(statistics.median(cl)), "median_rejected_chars": int(statistics.median(rl)),
             "rejected_longer_share": round(longer, 3)}
    json.dump(stats, open(os.path.join(folder, "stats.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    L = [f"# {meta.get('name', os.path.basename(os.path.abspath(folder)))}",
         "", f"- **Pairs:** {len(rows)}", f"- **License:** {meta.get('license') or 'TBD'}",
         "- **Language:** Turkish (tr)", "- **Task:** preference tuning (DPO / reward models)",
         "- **Origin:** every record is `ai-generated` (generator in each record). Not human-written, not human-verified yet.",
         "", "## What the rejected answers are",
         "The `rejected` text is written on purpose with one specific flaw (`rejected_reason`). It is NOT a sample of real model mistakes, "
         "so a model trained on it learns to avoid these constructed flaws, which can differ from its own errors.",
         "", "## Fields",
         "| Field | Description |", "|---|---|",
         "| id | handle-0001 style id |", "| prompt | user request (may hold earlier turns) |",
         "| chosen | preferred answer |", "| rejected | answer with the flaw named in rejected_reason |",
         "| rejected_reason | " + ", ".join(sorted(REASONS)) + " |",
         "| category, topic | content labels |", "| contributor, origin, generator | provenance |",
         "", "## Statistics",
         f"- Median chosen length: {stats['median_chosen_chars']} chars, rejected: {stats['median_rejected_chars']} chars",
         f"- Share of pairs where rejected is longer than chosen: {longer:.0%} (a model should not learn 'longer = better' or the opposite)",
         "", "| Rejected reason | Pairs |", "|---|---|"]
    for k, v in reasons.most_common():
        L.append(f"| {k} | {v} |")
    L += ["", "## Known limits",
          "- Small, single generator, no human review yet. Facts in chosen answers are not independently verified.",
          "- Constructed rejected answers; see above.",
          "- Legal status of model output and the generator's terms are not lawyer-reviewed (see DATA-LICENSE.md).",
          "", "---", SIGNATURE]
    open(os.path.join(folder, "DATASET-CARD.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("wrote data.jsonl, stats.json, DATASET-CARD.md")


if __name__ == "__main__":
    main()
