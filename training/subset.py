#!/usr/bin/env python3
"""Small, balanced DPO test subset from datasets/preference-tr/data.jsonl. (xafterman · woldan · xaeonn · wno91x)

  python subset.py            -> training/train.jsonl (about 1,800 pairs) and training/eval.jsonl (100 pairs)

All written pairs are kept; the rest is capped per rejected_reason so arithmetic does not dominate.
"""
import json
import os
import random
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "datasets", "preference-tr", "data.jsonl")
CAPS = {"wrong_fact": 450, "bad_turkish": 400, "ignores_instruction": 250, "hallucination": 300, "incomplete": 100}


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
    r = random.Random(27)
    pick = [x for x in rows if x["method"] == "written"]
    rest = defaultdict(list)
    for x in rows:
        if x["method"] != "written":
            rest[x["rejected_reason"]].append(x)
    for k, cap in CAPS.items():
        r.shuffle(rest[k])
        pick += rest[k][:cap]
    r.shuffle(pick)
    ev, tr = pick[:100], pick[100:]
    for name, part in (("train.jsonl", tr), ("eval.jsonl", ev)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            for x in part:
                f.write(json.dumps({"prompt": x["prompt"], "chosen": x["chosen"], "rejected": x["rejected"]}, ensure_ascii=False) + "\n")
    print(len(tr), "train,", len(ev), "eval")


if __name__ == "__main__":
    main()
