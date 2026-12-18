#!/usr/bin/env python3
"""Human spot-check workflow for submissions.

  sample: python review.py sample datasets/<ds>/submissions/<handle>.jsonl [--rate 0.1] [--min 20] [--seed N]
          -> writes datasets/<ds>/reviews/<handle>.csv for a human reviewer to fill (y/n columns).
  score:  python review.py score datasets/<ds>/reviews/<handle>.csv [--threshold 0.9] [--meta meta.json]
          -> writes reviews/<handle>.result.json (status pass/fail + sha256 of the submission).
  sample-set: python review.py sample-set datasets/<ds> [--n 100] [--seed N]
          -> one mixed sample over ALL submissions of a dataset (reviews/set.csv). Score it with
             `score reviews/set.csv`; the result covers every submission file by hash.

Columns depend on origin: human records get original/correct/turkish_ok/no_pii, ai-generated records get
correct/turkish_ok/no_pii (a human cannot check "written by a human" for model output). The checks used
are stored in the sample file, so score reads the same list.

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

CHECKS_HUMAN = ["original", "correct", "turkish_ok", "no_pii"]
CHECKS_AI = ["correct", "turkish_ok", "no_pii"]
CHECKS = CHECKS_HUMAN  # default when an older sample file stores no list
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
    checks = checks_for(rows)
    write_csv(os.path.join(out_dir, handle + ".csv"), picked, checks)
    with open(os.path.join(out_dir, handle + ".sample.json"), "w", encoding="utf-8") as f:
        json.dump({"sha256": sha256_file(a.file), "seed": seed, "sampled": k, "total": len(rows),
                   "checks": checks}, f, indent=2)
    print_sample_help(os.path.join(out_dir, handle + ".csv"), k, len(rows), checks)


def checks_for(rows):
    """Human-origin records need the 'original' check; model-generated ones do not."""
    return CHECKS_HUMAN if any(r.get("origin", "human") == "human" for r in rows) else CHECKS_AI


def write_csv(path, picked, checks):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "instruction", "input", "response"] + checks + ["notes"])
        for r in picked:
            w.writerow([r["id"], r["instruction"], r.get("input", ""), r["response"]] + [""] * (len(checks) + 1))


def print_sample_help(out, k, total, checks):
    print(f"{out}: {k} of {total} records to review. Fill {', '.join(checks)} with y/n "
          f"(original = written by a human, not copied; correct = factually right; turkish_ok = natural Turkish; "
          f"no_pii = no personal data).")


def submission_files(folder):
    sub = os.path.join(folder, "submissions")
    return sorted(os.path.join(sub, n) for n in os.listdir(sub) if n.endswith(".jsonl"))


def cmd_sample_set(a):
    files = submission_files(a.folder)
    rows, shas = [], {}
    for fp in files:
        shas[os.path.basename(fp)] = sha256_file(fp)
        rows += [json.loads(l) for l in open(fp, encoding="utf-8") if l.strip()]
    if not rows:
        sys.exit("no records")
    k = min(len(rows), a.n)
    seed = a.seed if a.seed is not None else int(hashlib.sha256("".join(shas.values()).encode()).hexdigest()[:8], 16)
    picked = random.Random(seed).sample(rows, k)
    checks = checks_for(rows)
    out_dir = os.path.join(a.folder, "reviews")
    write_csv(os.path.join(out_dir, "set.csv"), picked, checks)
    with open(os.path.join(out_dir, "set.sample.json"), "w", encoding="utf-8") as f:
        json.dump({"files": shas, "seed": seed, "sampled": k, "total": len(rows), "checks": checks}, f, indent=2)
    print_sample_help(os.path.join(out_dir, "set.csv"), k, len(rows), checks)


def cmd_score(a):
    handle = os.path.splitext(os.path.basename(a.file))[0]
    rev_dir = os.path.dirname(os.path.abspath(a.file))
    sample_info = json.load(open(os.path.join(rev_dir, handle + ".sample.json"), encoding="utf-8"))
    checks = sample_info.get("checks", CHECKS_HUMAN)
    sub_dir = os.path.join(os.path.dirname(rev_dir), "submissions")
    if "files" in sample_info:  # dataset-wide sample
        for name, sha in sample_info["files"].items():
            p = os.path.join(sub_dir, name)
            if not os.path.exists(p) or sha256_file(p) != sha:
                sys.exit(f"{name} changed after the sample was drawn; draw a new sample")
    else:
        sub_path = os.path.join(sub_dir, handle + ".jsonl")
        if not os.path.exists(sub_path):
            sys.exit(f"submission not found: {sub_path}")
        if sha256_file(sub_path) != sample_info["sha256"]:
            sys.exit("submission changed after the sample was drawn; draw a new sample")

    total = passed = 0
    problems = []
    with open(a.file, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            vals = [(row.get(c) or "").strip().lower() for c in checks]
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
              "threshold": a.threshold}
    if "files" in sample_info:
        result["files"] = sample_info["files"]
    else:
        result["sha256"] = sample_info["sha256"]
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
    ss = sub.add_parser("sample-set")
    ss.add_argument("folder")
    ss.add_argument("--n", type=int, default=100)
    ss.add_argument("--seed", type=int)
    ss.set_defaults(fn=cmd_sample_set)
    c = sub.add_parser("score")
    c.add_argument("file")
    c.add_argument("--threshold", type=float, default=0.90)
    c.add_argument("--meta")
    c.set_defaults(fn=cmd_score)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
