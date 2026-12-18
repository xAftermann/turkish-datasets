#!/usr/bin/env python3
"""Build data.jsonl from validated submissions, print coverage vs targets, run score.py.

Usage: python build.py datasets/community-instruct-tr
Only files that (a) pass validate.py, (b) whose contributor has a row in
contribution/acceptances.csv and (c) have a passing, current human spot-check
(reviews/<handle>.result.json, see review.py) are included.
--allow-unreviewed skips (c); for tests only, never for a release.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from review import sha256_file  # noqa: E402
KEEP = ["id", "instruction", "input", "response", "category", "topic", "difficulty", "register", "contributor",
        "origin", "generator"]

TARGETS = {
    "category_group": {"qa": (0.27, "general_qa+open_qa+closed_qa"),
                       "cls_ie": (0.13, "classification+information_extraction"),
                       "summ": (0.08, "summarization"),
                       "creative": (0.13, "brainstorming+creative_writing"),
                       "reasoning": (0.09, "reasoning"),
                       "language": (0.13, "rewriting+language_tasks"),
                       "coding": (0.04, "coding"),
                       "safety": (0.06, "safety (refusal, honesty, caution)"),
                       "dialogue": (0.07, "dialogue (multi-turn)")},
    "difficulty": {"easy": 0.30, "medium": 0.45, "hard": 0.25},
    "register": {"formal": 0.60, "informal": 0.40},
}
GROUP = {"general_qa": "qa", "open_qa": "qa", "closed_qa": "qa", "classification": "cls_ie",
         "information_extraction": "cls_ie", "summarization": "summ", "brainstorming": "creative",
         "creative_writing": "creative", "reasoning": "reasoning", "rewriting": "language",
         "language_tasks": "language", "coding": "coding", "safety": "safety", "dialogue": "dialogue"}


def load_acceptances():
    p = os.path.join(ROOT, "contribution", "acceptances.csv")
    acc = {}
    if os.path.exists(p):
        for row in csv.DictReader(open(p, encoding="utf-8")):
            if row.get("handle"):
                acc[row["handle"].strip()] = row.get("anonymous", "").strip().lower() in ("yes", "evet", "true", "1")
    return acc


def pct(c, total):
    return f"{100 * c / total:.1f}%" if total else "-"


def review_ok(folder, fp):
    """A submission needs a passing, still-valid human spot-check (see review.py)."""
    stem = os.path.splitext(os.path.basename(fp))[0]
    rp = os.path.join(folder, "reviews", stem + ".result.json")
    if not os.path.exists(rp):
        rp = os.path.join(folder, "reviews", "set.result.json")  # dataset-wide spot-check
        if not os.path.exists(rp):
            return "no review result (run review.py sample/score or sample-set/score)"
    res = json.load(open(rp, encoding="utf-8"))
    if res.get("status") != "pass":
        return "spot-check failed"
    expected = res["files"].get(os.path.basename(fp)) if "files" in res else res.get("sha256")
    if expected != sha256_file(fp):
        return "file changed after review (or not covered by the set sample), review again"
    return None


def main(folder, allow_unreviewed=False):
    sub_dir = os.path.join(folder, "submissions")
    acc = load_acceptances()
    records, skipped = [], []
    for fn in sorted(os.listdir(sub_dir)) if os.path.isdir(sub_dir) else []:
        if not fn.endswith(".jsonl"):
            continue
        fp = os.path.join(sub_dir, fn)
        res = subprocess.run([sys.executable, "-I", os.path.join(HERE, "validate.py"), fp],
                             capture_output=True, text=True)
        if res.returncode != 0:
            skipped.append((fn, "failed validation"))
            continue
        rows = [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
        handles = {r["contributor"] for r in rows if r.get("origin") == "human"}
        missing = [h for h in handles if h not in acc]
        if missing:
            skipped.append((fn, f"no acceptance record for: {', '.join(missing)}"))
            continue
        if not allow_unreviewed:
            why = review_ok(folder, fp)
            if why:
                skipped.append((fn, why))
                continue
        for r in rows:
            out = {k: r.get(k) for k in KEEP if k in r}
            out.setdefault("input", "")
            if r.get("origin") == "human" and acc.get(r["contributor"]):
                out["contributor"] = "anonymous"
            records.append(out)

    for fn, why in skipped:
        print(f"SKIPPED {fn}: {why}")
    if not records:
        sys.exit("no records to build")

    out_path = os.path.join(folder, "data.jsonl")
    with open(out_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {out_path}: {len(records)} records")

    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        pq.write_table(pa.Table.from_pylist(records), os.path.join(folder, "data.parquet"))
        print("wrote data.parquet")
    except ImportError:
        print("pyarrow not installed: skipped data.parquet (pip install pyarrow)")

    # coverage
    n = len(records)
    cov = {"records": n, "targets_missing": []}
    print("\nCoverage vs targets:")
    groups = Counter(GROUP[r["category"]] for r in records)
    for g, (t, label) in TARGETS["category_group"].items():
        share = groups[g] / n
        flag = "  <-- need more" if share < t * 0.7 else ""
        print(f"  {label:42s} {pct(groups[g], n):>6s} (target {t:.0%}){flag}")
        if flag:
            cov["targets_missing"].append(label)
    for dim in ("difficulty", "register"):
        cnt = Counter(r.get(dim) for r in records if r.get(dim))
        tot = sum(cnt.values())
        for v, t in TARGETS[dim].items():
            share = cnt[v] / tot if tot else 0
            flag = "  <-- need more" if tot and share < t * 0.7 else ""
            print(f"  {dim + '=' + v:42s} {pct(cnt[v], tot):>6s} (target {t:.0%}, {tot}/{n} labeled){flag}")
    topics = Counter(r.get("topic") for r in records if r.get("topic"))
    for t, c in topics.most_common():
        if c / n > 0.20:
            print(f"  topic={t} is {pct(c, n)} (> 20% cap)")
    by_c = Counter(r["contributor"] for r in records)
    for h, c in by_c.most_common():
        if h != "anonymous" and c / n > 0.15:
            print(f"  contributor {h} is {pct(c, n)} (> 15% cap)")
    json.dump(cov | {"categories": dict(Counter(r["category"] for r in records)),
                     "topics": dict(topics), "contributors": len(by_c)},
              open(os.path.join(folder, "coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # quality score
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "scored.jsonl")
        with open(tmp, "w", encoding="utf-8") as f:
            for r in records:
                # instruction/response are carried along so score.py can detect the schema (SFT fit etc.)
                f.write(json.dumps({"text": f"{r['instruction']} {r.get('input', '')} {r['response']}",
                                    "instruction": r["instruction"], "response": r["response"]},
                                   ensure_ascii=False) + "\n")
        cmd = [sys.executable, "-I", os.path.join(HERE, "score.py"), tmp, "--text-field", "text",
               "--out", os.path.join(folder, "quality-report.json"), "--label", "data.jsonl"]
        meta = os.path.join(folder, "meta.json")
        if os.path.exists(meta):
            cmd += ["--meta", meta]
        print("\n" + subprocess.run(cmd, capture_output=True, text=True).stdout.strip())


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--allow-unreviewed"]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], allow_unreviewed="--allow-unreviewed" in sys.argv)
