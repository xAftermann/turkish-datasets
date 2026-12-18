#!/usr/bin/env python3
"""Human spot-check workflow for submissions.

  sample: python review.py sample datasets/<ds>/submissions/<handle>.jsonl [--rate 0.1] [--min 20] [--seed N]
          -> writes datasets/<ds>/reviews/<handle>.csv for a human reviewer to fill (y/n columns).
  score:  python review.py score datasets/<ds>/reviews/<handle>.csv [--threshold 0.9] [--meta meta.json]
          -> writes reviews/<handle>.result.json (status pass/fail + sha256 of the submission).

build.py only accepts a submission whose result.json says pass AND whose sha256 still matches,
so editing a file after review invalidates the review.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import sys

CHECKS = ["original", "correct", "turkish_ok", "no_pii"]
YES = {"y", "yes", "e", "evet", "1", "true"}
NO = {"n", "no", "h", "hayir", "hayır", "0", "false"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def reviews_dir_for(sub_path):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sub_path))), "reviews")


def cmd_sample(a):
    rows = [json.loads(l) for l in open(a.file, encoding="utf-8") if l.strip()]
    if not rows:
        sys.exit("empty submission")
    k = min(len(rows), max(a.min, int(len(rows) * a.rate + 0.999)))
    seed = a.seed if a.seed is not None else int(sha256_file(a.file)[:8], 16)
    picked = random.Random(seed).sample(rows, k)
    handle = os.path.splitext(os.path.basename(a.file))[0]
    out_dir = reviews_dir_for(a.file)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, handle + ".csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "instruction", "input", "response"] + CHECKS + ["notes"])
        for r in picked:
            w.writerow([r["id"], r["instruction"], r.get("input", ""), r["response"], "", "", "", "", ""])
    with open(os.path.join(out_dir, handle + ".sample.json"), "w", encoding="utf-8") as f:
        json.dump({"sha256": sha256_file(a.file), "seed": seed, "sampled": k, "total": len(rows)}, f, indent=2)
    print(f"{out}: {k} of {len(rows)} records to review. Fill {', '.join(CHECKS)} with y/n "
          f"(original = written by a human, not copied; correct = factually right; turkish_ok = natural Turkish; "
          f"no_pii = no personal data).")


def cmd_score(a):
    handle = os.path.splitext(os.path.basename(a.file))[0]
    rev_dir = os.path.dirname(os.path.abspath(a.file))
    sample_info = json.load(open(os.path.join(rev_dir, handle + ".sample.json"), encoding="utf-8"))
    sub_path = os.path.join(os.path.dirname(rev_dir), "submissions", handle + ".jsonl")
    if not os.path.exists(sub_path):
        sys.exit(f"submission not found: {sub_path}")
    if sha256_file(sub_path) != sample_info["sha256"]:
        sys.exit("submission changed after the sample was drawn; draw a new sample")

    total = passed = 0
    problems = []
    with open(a.file, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            vals = [(row.get(c) or "").strip().lower() for c in CHECKS]
            if any(v not in YES | NO for v in vals):
                problems.append(row["id"])
                continue
            total += 1
            passed += all(v in YES for v in vals)
    if problems:
        sys.exit(f"{len(problems)} rows not filled with y/n yet (e.g. {', '.join(problems[:3])})")
    if total != sample_info["sampled"]:
        sys.exit("rows were added or removed from the review file")
    rate = passed / total
    status = "pass" if rate >= a.threshold else "fail"
    result = {"status": status, "pass_rate": round(rate, 4), "reviewed": total, "passed": passed,
              "threshold": a.threshold, "sha256": sample_info["sha256"]}
    json.dump(result, open(os.path.join(rev_dir, handle + ".result.json"), "w", encoding="utf-8"), indent=2)
    print(f"{handle}: {passed}/{total} passed ({rate:.1%}) -> {status.upper()}")
    if a.meta and status == "pass":
        meta = json.load(open(a.meta, encoding="utf-8")) if os.path.exists(a.meta) else {}
        meta["label_agreement"] = round(rate, 4)
        json.dump(meta, open(a.meta, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"wrote label_agreement={rate:.4f} to {a.meta}")
    sys.exit(0 if status == "pass" else 1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("file")
    s.add_argument("--rate", type=float, default=0.10)
    s.add_argument("--min", type=int, default=20)
    s.add_argument("--seed", type=int)
    s.set_defaults(fn=cmd_sample)
    c = sub.add_parser("score")
    c.add_argument("file")
    c.add_argument("--threshold", type=float, default=0.90)
    c.add_argument("--meta")
    c.set_defaults(fn=cmd_score)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
