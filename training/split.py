#!/usr/bin/env python3
"""Leak-free train/test split for the DPO check. (xafterman · woldan · xaeonn · wno91x)

  python split.py   (from the repo root or training/)  ->  trainset.jsonl, test-written.jsonl, test-seen.jsonl, test-unseen.jsonl

 test-written : 80 hand-written pairs, never trained on (the honest test: free-form, not rule-based)
 test-seen    : 100 rule-based pairs from families that are in training, prompts never trained on
 test-unseen  : 100 pairs from 4 families held out completely (leap, roman, ctof, gcd): does it generalise to a new skill?
 trainset     : the 200 other written pairs + at most 45 pairs per remaining family, wrong_fact capped at 900
"""
import json
import os
import random
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "datasets", "preference-tr", "data.jsonl")
UNSEEN = {"leap", "roman", "ctof", "gcd"}


def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def dump(name, rows):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
        for x in rows:
            f.write(json.dumps({"id": x["id"], "family": x.get("family", "written"), "reason": x["rejected_reason"], "prompt": x["prompt"],
                                "chosen": x["chosen"], "rejected": x["rejected"]}, ensure_ascii=False) + "\n")


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
    r = random.Random(27)
    written = [x for x in rows if x["method"] == "written"]
    r.shuffle(written)
    test_w, train_w = written[:80], written[80:]
    fam = defaultdict(list)
    for x in rows:
        if x["method"] != "written":
            fam[x["family"]].append(x)
    unseen = [x for f in UNSEEN for x in fam.pop(f, [])]
    r.shuffle(unseen)
    test_u = unseen[:100]
    seen_pool = [x for f in sorted(fam) for x in fam[f]]
    r.shuffle(seen_pool)
    test_s = seen_pool[:100]
    test_prompts = {norm(x["prompt"]) for x in test_w + test_s + test_u}
    train = list(train_w)
    wrong = 0
    for f in sorted(fam):
        v = [x for x in fam[f] if norm(x["prompt"]) not in test_prompts]
        longer = [x for x in v if len(x["rejected"]) > len(x["chosen"])]
        rest = [x for x in v if len(x["rejected"]) <= len(x["chosen"])]
        r.shuffle(longer)
        r.shuffle(rest)
        mix = []
        while len(mix) < 45 and (longer or rest):
            for pool in (longer, rest):
                if pool and len(mix) < 45:
                    mix.append(pool.pop())
        for x in mix:
            if x["rejected_reason"] == "wrong_fact":
                if wrong >= 900:
                    continue
                wrong += 1
            train.append(x)
    r.shuffle(train)
    assert not ({norm(x["prompt"]) for x in train} & test_prompts)
    dump("trainset.jsonl", train)
    dump("test-written.jsonl", test_w)
    dump("test-seen.jsonl", test_s)
    dump("test-unseen.jsonl", test_u)
    print(len(train), "train;", len(test_w), "written,", len(test_s), "seen,", len(test_u), "unseen test")


if __name__ == "__main__":
    main()
