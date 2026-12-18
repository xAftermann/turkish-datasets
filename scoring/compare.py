#!/usr/bin/env python3
"""Compare Turkish text quality of several JSONL datasets with the same measurements.

Usage:
  python compare.py ours.jsonl:instruction,input,response  other.jsonl:text  [more ...] [--max 20000]

Each argument is  path[:field1,field2,...]  (fields are joined with a space; default field is 'text').
For a fair comparison every dataset is measured the same way, on at most --max records.
The numbers measure surface quality only. They do not measure factual accuracy or usefulness for training.
"""
import json
import math
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pii import HARD, find_pii  # noqa: E402
from score import HTML, MOJIBAKE, is_turkish, tokens  # noqa: E402

TR_SPECIAL = set("çğıöşüÇĞİÖŞÜ")
EN_STOP = set("the and of to in is are was were be been that this with for as on at by from it its or not "
              "have has had you your they their we our he she his her which what when where who how".split())


def measure(spec, limit):
    head, _, tail = spec.rpartition(":")
    if head and len(head) > 1 and tail and "/" not in tail and "\\" not in tail:
        path, fields = head, tail          # path:field1,field2
    else:
        path, fields = spec, ""            # plain path (may contain a drive letter like C:)
    fields = [f for f in (fields or "text").split(",") if f]
    recs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            parts = [r.get(k) for k in fields if isinstance(r.get(k), str) and r.get(k).strip()]
            if parts:
                recs.append(" ".join(parts))
            if len(recs) >= limit:
                break
    n = len(recs)
    if not n:
        return {"name": os.path.basename(path), "records": 0}
    letters = tr_special = 0
    toks_all, bigrams = [], Counter()
    tr = moji = html = pii = en_tokens = 0
    openings = Counter()
    seen = Counter()
    for t in recs:
        letters += sum(c.isalpha() for c in t)
        tr_special += sum(c in TR_SPECIAL for c in t)
        tk = tokens(t)
        toks_all.extend(tk)
        bigrams.update(zip(tk, tk[1:]))
        tr += is_turkish(t)
        moji += bool(MOJIBAKE.search(t))
        html += bool(HTML.search(t))
        pii += bool(find_pii(t) & set(HARD))
        en_tokens += sum(x in EN_STOP for x in tk)
        openings[" ".join(tk[:2])] += 1
        seen[t.strip()] += 1
    lens = sorted(len(t) for t in recs)
    ent = -sum((c / n) * math.log(c / n) for c in openings.values())
    sample = toks_all[:200000]
    return {
        "name": os.path.basename(path),
        "records": n,
        "median chars": lens[n // 2],
        "turkish rate": tr / n,
        "special-char share of letters": tr_special / max(1, letters),
        "mojibake rate": moji / n,
        "html rate": html / n,
        "personal-data rate": pii / n,
        "english-stopword share of tokens": en_tokens / max(1, len(toks_all)),
        "exact duplicate rate": sum(c - 1 for c in seen.values()) / n,
        "distinct-1 (first 200k tokens)": len(set(sample)) / max(1, len(sample)),
        "distinct-2 (first 200k tokens)": len(set(zip(sample, sample[1:]))) / max(1, len(sample) - 1),
        "opening diversity (0-1)": ent / math.log(n) if n > 1 else 0,
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    limit = 20000
    if "--max" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--max") + 1])
        args = [a for a in args if a != str(limit)]
    if not args:
        sys.exit(__doc__)
    results = [measure(a, limit) for a in args]
    keys = [k for k in results[0] if k != "name"]
    w = max(len(k) for k in keys) + 2
    print("".ljust(w) + "".join(r["name"][:22].ljust(24) for r in results))
    for k in keys:
        row = k.ljust(w)
        for r in results:
            v = r.get(k, "")
            row += (f"{v:.4f}" if isinstance(v, float) else str(v)).ljust(24)
        print(row)
    print("\nHigher is better: turkish rate, distinct-1/2, opening diversity. "
          "Lower is better: mojibake, html, personal-data, english-stopword share, duplicates.")


if __name__ == "__main__":
    main()
