#!/usr/bin/env python3
"""Check a dataset for overlap with benchmark/test sets (so we do not leak eval data into training data).

Usage:
  python contamination.py data.jsonl bench1.jsonl [bench2.jsonl ...] [--n 8] [--meta meta.json]

Benchmarks are supplied by the maintainers (JSONL, any string fields are read). A record is flagged when
it shares an n-word sequence (default 8) with any benchmark text, or its whole instruction equals a
benchmark text. With --meta the result is written to meta.json (benchmark_overlap_checked / rate).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import tokens  # noqa: E402


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


def grams(toks, n):
    return {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("bench", nargs="+")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--meta")
    a = ap.parse_args()

    bench_grams, bench_full = set(), set()
    for bp in a.bench:
        for line in open(bp, encoding="utf-8"):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            for s in strings(rec):
                tk = tokens(s)
                if len(tk) >= 3:
                    bench_full.add(" ".join(tk))
                bench_grams |= grams(tk, a.n)
    if not bench_grams and not bench_full:
        sys.exit("benchmark files are empty")

    total, flagged = 0, []
    for line in open(a.data, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        total += 1
        hit = False
        for field in ("instruction", "input", "response", "text"):
            v = r.get(field)
            if not isinstance(v, str) or not v.strip():
                continue
            tk = tokens(v)
            if field == "instruction" and " ".join(tk) in bench_full:
                hit = True
            if grams(tk, a.n) & bench_grams:
                hit = True
        if hit:
            flagged.append(r.get("id", total))
    rate = len(flagged) / max(1, total)
    print(f"{a.data}: {len(flagged)}/{total} records overlap with benchmarks ({rate:.2%})")
    if flagged:
        print("flagged ids:", ", ".join(map(str, flagged[:50])), "..." if len(flagged) > 50 else "")
    if a.meta:
        meta = json.load(open(a.meta, encoding="utf-8")) if os.path.exists(a.meta) else {}
        meta["benchmark_overlap_checked"] = True
        meta["benchmark_overlap_rate"] = round(rate, 6)
        meta["benchmarks_checked"] = [os.path.basename(b) for b in a.bench]
        json.dump(meta, open(a.meta, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"updated {a.meta}")
    sys.exit(1 if flagged else 0)


if __name__ == "__main__":
    main()
