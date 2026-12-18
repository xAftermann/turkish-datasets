#!/usr/bin/env python3
"""Leak-free train/test split for the DPO check. (xafterman · woldan · xaeonn · wno91x)

  python split.py   (from the repo root or training/)  ->  trainset.jsonl, test-written.jsonl, test-seen.jsonl, test-unseen.jsonl

 test-written : 80 `written` pairs (written one by one, not by a rule), never trained on (the honest test: free-form, not rule-based)
 test-seen    : 100 rule-based pairs from families that are in training, prompts never trained on
 test-unseen  : 100 pairs from 4 families held out completely (leap, roman, ctof, gcd): does it generalise to a new skill?
 test-model    : 100 pairs whose rejected answer is a real answer of a small model (method onpolicy), prompts never trained on
 trainset     : the other written pairs + at most 45 pairs per remaining rule family (wrong_fact capped at 900) + all other onpolicy pairs
 trainset-nomodel : same without the onpolicy pairs (to see what they add)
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
    model = []
    for x in rows:
        if x["method"] == "onpolicy":
            model.append(x)
        elif x["method"] != "written":
            fam[x["family"]].append(x)
    unseen = [x for f in UNSEEN for x in fam.pop(f, [])]
    r.shuffle(unseen)
    test_u = unseen[:100]
    seen_pool = [x for f in sorted(fam) for x in fam[f]]
    r.shuffle(seen_pool)
    test_s = seen_pool[:100]
    r.shuffle(model)
    wp = {norm(x["prompt"]) for x in test_w}
    model = [x for x in model if norm(x["prompt"]) not in wp]
    pm = defaultdict(list)
    for x in model:
        pm[norm(x["prompt"])].append(x)
    allw = {norm(x["prompt"]) for x in written}
    keys = sorted(k for k in pm if k not in allw)  # test prompts must not be written prompts that are trained on
    r.shuffle(keys)
    test_m = [pm[k][0] for k in keys[:100]]
    train_m = [x for k in sorted(pm) if k not in set(keys[:100]) for x in pm[k]]
    test_prompts = {norm(x["prompt"]) for x in test_w + test_s + test_u + test_m}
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
    train_m = [x for x in train_m if norm(x["prompt"]) not in test_prompts]
    base = list(train)
    train = train + train_m
    r.shuffle(train)
    r.shuffle(base)
    bad = [x for x in train if norm(x["prompt"]) in test_prompts]
    assert not bad, [(x["method"], x.get("family"), x["prompt"][:50]) for x in bad[:5]]
    dump("trainset.jsonl", train)
    dump("trainset-nomodel.jsonl", base)
    dump("test-model.jsonl", test_m)
    dump("test-written.jsonl", test_w)
    dump("test-seen.jsonl", test_s)
    dump("test-unseen.jsonl", test_u)
    print(len(train), "train (", len(base), "without model pairs);", len(test_m), "model,", len(test_w), "written,", len(test_s), "seen,", len(test_u), "unseen test")


if __name__ == "__main__":
    main()
