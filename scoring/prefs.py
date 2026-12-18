#!/usr/bin/env python3
"""Preference pairs (chosen / rejected) for DPO / reward models.
(xafterman · woldan · xaeonn · wno91x)

  python prefs.py sample <datasets/name> [n]  draw a mixed sample for human review (reviews/set.csv)
  python prefs.py score <reviews/set.csv>     score the filled sheet
  python prefs.py balanced <datasets/name> [cap]  write balanced.jsonl (cap pairs per family)
  python prefs.py check <datasets/name>   validate every file in submissions/, write data.jsonl,
                                          stats.json and DATASET-CARD.md

Record fields: id, prompt, chosen, rejected, rejected_reason, category, topic, contributor, origin, generator
`rejected` is written on purpose with one specific flaw (rejected_reason). It is not a model's real mistake,
the card says so. Hard PII, identical chosen/rejected, duplicate prompts and Turkish-less text are errors.
"""
import csv
import hashlib
import json
import os
import random
import re
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pii import find_pii  # noqa: E402

REASONS = {"wrong_fact", "ignores_instruction", "bad_turkish", "unsafe_compliance", "over_refusal",
           "hallucination", "rude_or_unhelpful", "too_vague", "verbose_padding", "incomplete", "weaker_model"}
REQUIRED = ["id", "prompt", "chosen", "rejected", "rejected_reason", "category", "topic",
            "contributor", "origin", "generator"]
SIGNATURE = ("Prepared by xafterman · woldan · xaeonn · wno91x\nCommunity: https://discord.gg/6dAdB9UCun")
KEEPALL = {"written", "onpolicy"}  # kept whole in balanced.jsonl
METHODS = {"written", "template", "derived", "onpolicy"}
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
    seen_ids, seen_prompts, seen_pairs = set(), {}, set()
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
            if r.get("method", "written") not in METHODS:
                errors.append(f"{loc}: method must be one of {sorted(METHODS)}")
            if r["origin"] != "ai-generated":
                errors.append(f"{loc}: only origin ai-generated is supported here")
            if norm(r["chosen"]) == norm(r["rejected"]):
                errors.append(f"{loc}: chosen and rejected are the same")
            key = norm(r["prompt"])
            same_chosen = key in seen_prompts and seen_prompts[key][1] == norm(r["chosen"])
            if key in seen_prompts and not (r.get("method") in ("derived", "onpolicy") and same_chosen):
                errors.append(f"{loc}: prompt already used in {seen_prompts[key][0]}")
            elif key in seen_prompts and (key, norm(r["rejected"])) in seen_pairs:
                errors.append(f"{loc}: same prompt and rejected answer already used")
            seen_prompts.setdefault(key, (loc, norm(r["chosen"])))
            seen_pairs.add((key, norm(r["rejected"])))
            for fld in ("prompt", "chosen", "rejected"):
                hard = find_pii(r[fld]) & {"email", "phone", "tc_id", "iban", "card"}
                if hard:
                    errors.append(f"{loc}: personal data in {fld}: {', '.join(sorted(hard))}")
            if r.get("method", "written") == "written" and not any(c in TR_CHARS for c in r["chosen"]) and len(r["chosen"]) > 120:
                errors.append(f"{loc}: chosen has no Turkish characters, check the text")
            if r.get("method", "written") == "written" and len(r["chosen"]) < 2:
                errors.append(f"{loc}: chosen too short")
            if r.get("method", "written") == "written" and r["rejected_reason"] != "too_vague" and len(r["rejected"]) < 8:
                errors.append(f"{loc}: rejected too short")
            rows.append(r)
    return rows, errors


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def pick_even(v, cap, r):
    """Take up to cap pairs, alternating rejected-longer and rejected-shorter ones so length does not give the answer away."""
    longer = [x for x in v if len(x["rejected"]) > len(x["chosen"])]
    rest = [x for x in v if len(x["rejected"]) <= len(x["chosen"])]
    r.shuffle(longer)
    r.shuffle(rest)
    out = []
    while len(out) < cap and (longer or rest):
        for pool in (longer, rest):
            if pool and len(out) < cap:
                out.append(pool.pop())
    return out


def cmd_balanced(folder, cap):
    data = os.path.join(folder, "data.jsonl")
    if not os.path.exists(data):
        sys.exit("run check first")
    rows = [json.loads(l) for l in open(data, encoding="utf-8") if l.strip()]
    r = random.Random(27)
    fam = {}
    for x in rows:
        fam.setdefault(x.get("family", "written") if x.get("method", "written") not in KEEPALL else "written", []).append(x)
    out = []
    for k, v in sorted(fam.items()):
        if k != "written":
            v = pick_even(v, cap, r)
        out += v
    r.shuffle(out)
    # no rejected_reason may exceed reason_cap rule-based pairs
    kept, used = [], Counter()
    for x in out:
        if x.get("method", "written") not in KEEPALL:
            if used[x["rejected_reason"]] >= 3000:
                continue
            used[x["rejected_reason"]] += 1
        kept.append(x)
    out = kept
    with open(os.path.join(folder, "balanced.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    rc = Counter(x["rejected_reason"] for x in out)
    print(f"{len(out)} pairs in {len(fam)} families (cap {cap} per family and 3000 per reason, all written and onpolicy pairs kept, rejected-longer share {sum(len(x['rejected']) > len(x['chosen']) for x in out) / len(out):.2f})")
    print(dict(rc.most_common()))


def cmd_sample(folder, n):
    data = os.path.join(folder, "data.jsonl")
    if not os.path.exists(data):
        sys.exit("run check first")
    rows = [json.loads(l) for l in open(data, encoding="utf-8") if l.strip()]
    r = random.Random(sha(data))
    written = [x for x in rows if x.get("method", "written") == "written"]
    other = [x for x in rows if x.get("method", "written") != "written"]
    take = r.sample(written, min(len(written), n * 2 // 5))
    groups = {}
    for x in other:
        groups.setdefault((x["method"], x["rejected_reason"], x["category"]), []).append(x)
    keys = sorted(groups)
    for g in groups.values():
        r.shuffle(g)
    while len(take) < n and any(groups.values()):
        for k in keys:
            if groups[k] and len(take) < n:
                take.append(groups[k].pop())
    r.shuffle(take)
    os.makedirs(os.path.join(folder, "reviews"), exist_ok=True)
    cols = ["id", "method", "rejected_reason", "prompt", "chosen", "rejected", "chosen_ok", "rejected_flawed", "no_pii"]
    with open(os.path.join(folder, "reviews", "set.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for x in take:
            w.writerow([x["id"], x.get("method", "written"), x["rejected_reason"], x["prompt"], x["chosen"], x["rejected"], "", "", ""])
    json.dump({"n": len(take), "ids": [x["id"] for x in take], "data_sha256": sha(data)},
              open(os.path.join(folder, "reviews", "set.sample.json"), "w", encoding="utf-8"), indent=2)
    open(os.path.join(folder, "reviews", "HOW-TO-FILL.md"), "w", encoding="utf-8", newline="\n").write(HOWTO)
    print(f"{len(take)} rows -> {folder}/reviews/set.csv")


HOWTO = """# Nasıl doldurulur (insan kontrolü)

`set.csv` dosyasını Excel ya da LibreOffice ile aç (UTF-8). Her satır için son üç sütuna **e** veya **h** yaz:

- `chosen_ok`: `chosen` cevabı doğru, Türkçesi düzgün ve isteğe uygun mu?
- `rejected_flawed`: `rejected` cevabı `rejected_reason` sütunundaki hatayı gerçekten taşıyor mu ve `chosen`'dan açıkça daha kötü mü?
- `no_pii`: Satırda gerçek kişiye ait kişisel veri YOK mu? (yoksa e)

Bu kontrolü veriyi yazan model değil, bir insan yapmalı. Bittiğinde:

    python tdc.py prefs score datasets/preference-tr/reviews/set.csv
"""


def cmd_score(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig", newline="")))
    cols = ["chosen_ok", "rejected_flawed", "no_pii"]
    for i, x in enumerate(rows, 2):
        for c in cols:
            if (x.get(c) or "").strip().lower() not in ("e", "h", "y", "n"):
                sys.exit(f"row {i}: {c} must be e or h")
    yes = lambda v: v.strip().lower() in ("e", "y")
    out = {"rows": len(rows)}
    by = {}
    for c in cols:
        out[c] = round(sum(yes(x[c]) for x in rows) / len(rows), 3)
    for m in sorted({x["method"] for x in rows}):
        sub = [x for x in rows if x["method"] == m]
        by[m] = {"rows": len(sub), **{c: round(sum(yes(x[c]) for x in sub) / len(sub), 3) for c in cols}}
    out["by_method"] = by
    folder = os.path.dirname(os.path.dirname(os.path.abspath(csv_path)))
    data = os.path.join(folder, "data.jsonl")
    out["data_sha256"] = sha(data) if os.path.exists(data) else None
    sample = json.load(open(os.path.join(os.path.dirname(os.path.abspath(csv_path)), "set.sample.json"), encoding="utf-8"))
    out["matches_sample"] = out["data_sha256"] == sample["data_sha256"]
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(csv_path)), "set.result.json"), "w", encoding="utf-8"), indent=2)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if not out["matches_sample"]:
        print("WARNING: data.jsonl changed after the sample was drawn; the result covers the old data.")


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "balanced":
        return cmd_balanced(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 200)
    if len(sys.argv) >= 3 and sys.argv[1] == "sample":
        return cmd_sample(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    if len(sys.argv) == 3 and sys.argv[1] == "score":
        return cmd_score(sys.argv[2])
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    folder = sys.argv[2]
    rows, errors = load(folder)
    for e in errors[:50]:
        print("ERROR", e)
    if len(errors) > 50:
        print(f"... and {len(errors) - 50} more")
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
    methods = Counter(r.get("method", "written") for r in rows)
    stats = {"pairs": len(rows), "methods": dict(methods), "families": dict(Counter(r.get("family", "written") for r in rows).most_common()), "rejected_reasons": dict(reasons), "categories": dict(cats),
             "median_chosen_chars": int(statistics.median(cl)), "median_rejected_chars": int(statistics.median(rl)),
             "rejected_longer_share": round(longer, 3),
             "rejected_longer_by_method": {m: round(sum(1 for r in rows if r.get("method", "written") == m and len(r["rejected"]) > len(r["chosen"])) / c, 3)
                                           for m, c in methods.items()}}
    json.dump(stats, open(os.path.join(folder, "stats.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    mtab = ["", "## Methods (filter on the `method` field)", "| method | pairs | what it is |", "|---|---|---|"]
    desc = {"written": "pairs written one by one by the model (not by a rule), free-form topics", "template": "rule-based pairs with a checkable answer (arithmetic, Turkish casing, alphabet order, plurals, sorting, counting, invented-name calibration)",
            "derived": "chosen = an answer from synthetic-instruct-tr, rejected = the same answer with ç ğ ı ö ş ü stripped",
            "onpolicy": "chosen = our answer (synthetic-instruct-tr or a written pair), rejected = a real answer of a small open model (Qwen2.5-0.5B-Instruct, Apache-2.0), not constructed"}
    for k, v in methods.most_common():
        mtab.append(f"| {k} | {v} | {desc.get(k, '')} |")
    mtab += ["", "Template and derived pairs are formulaic. They teach those specific skills and add volume; they do not replace broad written data. "
             "Weight or filter by `method` when training."]
    mtab += ["", f"## Families", f"{len(stats['families'])} families (the rule or source a pair came from, field `family`). "
             "The biggest ones: " + ", ".join(f"{k} {v}" for k, v in list(stats["families"].items())[:6]) + ". "
             "`python tdc.py prefs balanced <folder> [cap]` writes `balanced.jsonl` with at most `cap` pairs per family (default 200) and all written pairs, "
             "and at most 3,000 pairs per `rejected_reason`, so no single rule dominates training."]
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
         *mtab,
         "", "## Statistics",
         f"- Median chosen length: {stats['median_chosen_chars']} chars, rejected: {stats['median_rejected_chars']} chars",
         f"- Share of pairs where rejected is longer than chosen: {longer:.0%} overall; by method: "
         + ", ".join(f"{m} {v:.0%}" for m, v in stats["rejected_longer_by_method"].items())
         + ". Length alone should not separate chosen from rejected; check this before training.",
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
