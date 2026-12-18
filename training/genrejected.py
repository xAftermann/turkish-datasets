#!/usr/bin/env python3
"""Real model mistakes as rejected answers. (xafterman · woldan · xaeonn · wno91x)

  ..\\.venv-train\\Scripts\\python.exe training\\genrejected.py          (needs a GPU or hours of CPU; writes rawmodel.jsonl and the fitted pairs)
  ..\\.venv-train\\Scripts\\python.exe training\\genrejected.py --new    (after editing the data: refresh changed answers, drop removed prompts, generate only for new prompts)
  python training\\genrejected.py --fit                                  (only redo the length fitting from rawmodel.jsonl)

For every prompt of synthetic-instruct-tr and every `written` preference pair, a small open model
(Qwen2.5-0.5B-Instruct, Apache-2.0) answers twice with sampling. Our own answer is `chosen`, the model's answer is `rejected`.
Writes datasets/preference-tr/submissions/onpolicy.jsonl (method onpolicy, reason weaker_model).
Pairs are dropped when the model's answer is empty, very short, almost the same as ours, or contains personal data.
These are the small model's real errors, not constructed ones; but our answer is not guaranteed better in every pair
(that is what the human review sheet is for).
"""
import json
import os
import random
import re
import sys
from difflib import SequenceMatcher

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scoring"))
from pii import find_pii  # noqa: E402

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
OUT = os.path.join(ROOT, "datasets", "preference-tr", "submissions", "onpolicy.jsonl")
GEN = "chosen: {}; rejected: Qwen2.5-0.5B-Instruct (Apache-2.0)"
BS, NEW, SAMPLES = 24, 280, ((0.7, 40), (1.0, 80))


def sources():
    items = []
    for l in open(os.path.join(ROOT, "datasets", "synthetic-instruct-tr", "data.jsonl"), encoding="utf-8"):
        x = json.loads(l)
        p = x["instruction"] + (("\n\n" + x["input"]) if x["input"] else "")
        items.append((p, x["response"], x["category"], x.get("topic", "other"), x["generator"]))
    for l in open(os.path.join(ROOT, "datasets", "preference-tr", "data.jsonl"), encoding="utf-8"):
        x = json.loads(l)
        if x["method"] == "written":
            items.append((x["prompt"], x["chosen"], x["category"], x.get("topic", "other"), x["generator"]))
    seen, out = set(), []
    for it in items:
        k = (it[0], it[1])
        if k not in seen:
            seen.add(k)
            out.append(it)
    return out


def trim(text, finished):
    text = text.strip()
    if finished:
        return text
    cut = max(text.rfind(c) for c in ".!?\n")
    return text[:cut + 1].strip() if cut > len(text) * 0.4 else text


def fit(rows):
    """The small model writes long answers and ours are short, so length would give the answer away.
    Cut the model's answer at the sentence end closest to a random target of 0.6-1.5x our length (never inside a sentence);
    skip the pair when even its first sentence is more than twice the target."""
    r = random.Random(27)
    out, skipped = [], 0
    norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
    written = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, "datasets", "preference-tr", "submissions"))):
        if fn.startswith("neptune"):
            for l in open(os.path.join(ROOT, "datasets", "preference-tr", "submissions", fn), encoding="utf-8"):
                if l.strip():
                    w = json.loads(l)
                    written[norm(w["prompt"])] = norm(w["chosen"])
    for x in rows:
        if norm(x["prompt"]) in written and written[norm(x["prompt"])] != norm(x["chosen"]):
            skipped += 1  # same prompt as a written pair with another chosen answer
            continue
        target = max(40, len(x["chosen"])) * r.uniform(0.6, 1.5)
        sents = re.split(r"(?<=[.!?])\s+|\n+", x["rejected"])
        cands, text = [], ""
        for sn in sents:
            if not sn.strip():
                continue
            text = (text + " " + sn).strip() if text else sn.strip()
            cands.append(text)
        if not cands:
            skipped += 1
            continue
        text = min(cands, key=lambda c: abs(len(c) - target))
        if len(text) > 2 * target or len(text) < 12:
            skipped += 1
            continue
        out.append({**x, "rejected": text})
    print("fit:", len(out), "kept,", skipped, "skipped, rejected longer share", round(sum(len(x["rejected"]) > len(x["chosen"]) for x in out) / len(out), 2))
    return out


def write(rows):
    random.Random(27).shuffle(rows)
    for n, r in enumerate(rows, 1):
        r["id"] = f"model-{n:05d}"
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], **{k: v for k, v in r.items() if k != "id"}}, ensure_ascii=False) + "\n")
    print(len(rows), "pairs ->", OUT)


def main():
    if "--fit" in sys.argv:
        rows = [json.loads(l) for l in open(os.path.join(HERE, "rawmodel.jsonl"), encoding="utf-8")]
        return write(fit(rows))
    items = sources()
    kept = []
    if "--new" in sys.argv:
        now = {}
        for it in items:
            now.setdefault(it[0], []).append(it)
        for l in open(os.path.join(HERE, "rawmodel.jsonl"), encoding="utf-8"):
            x = json.loads(l)
            if x["prompt"] in now:
                it = next((i for i in now[x["prompt"]] if i[1] == x["chosen"]), now[x["prompt"]][0])
                x.update(chosen=it[1], category=it[2], topic=it[3], generator=GEN.format(it[4]))
                kept.append(x)
        have = {x["prompt"] for x in kept}
        items = [i for i in items if i[0] not in have]
        print(len(kept), "answers kept", flush=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print("device:", dev, flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, use_kernels=False).to(dev).eval()
    print(len(items), "prompts", flush=True)
    order = sorted(range(len(items)), key=lambda i: len(items[i][0]))
    outs = {}
    torch.manual_seed(27)
    for si, (temp, top_k) in enumerate(SAMPLES):
        for b in range(0, len(order), BS):
            idx = order[b:b + BS]
            texts = [tok.apply_chat_template([{"role": "user", "content": items[i][0]}], tokenize=False, add_generation_prompt=True) for i in idx]
            x = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(dev)
            with torch.no_grad():
                y = model.generate(**x, max_new_tokens=NEW, do_sample=True, temperature=temp, top_k=top_k, top_p=1.0, pad_token_id=tok.pad_token_id)
            for k, i in enumerate(idx):
                g = y[k][x["input_ids"].shape[1]:]
                finished = bool((g == tok.eos_token_id).any()) or bool((g == tok.convert_tokens_to_ids("<|im_end|>")).any())
                outs[(si, i)] = trim(tok.decode(g, skip_special_tokens=True), finished)
            print(f"sample {si} {min(b + BS, len(order))}/{len(order)}", flush=True)
    rows, drop = [], {"short": 0, "similar": 0, "pii": 0, "dup": 0}
    seen = set()
    for (si, i), rej in sorted(outs.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        p, c, cat, topic, gen = items[i]
        if len(rej) < 12:
            drop["short"] += 1
            continue
        if SequenceMatcher(None, rej.lower()[:600], c.lower()[:600]).ratio() > 0.8:
            drop["similar"] += 1
            continue
        if find_pii(p) or find_pii(c) or find_pii(rej):
            drop["pii"] += 1
            continue
        k = (p, rej)
        if k in seen:
            drop["dup"] += 1
            continue
        seen.add(k)
        rows.append({"prompt": p, "chosen": c, "rejected": rej, "rejected_reason": "weaker_model", "category": cat, "topic": topic,
                     "contributor": "neptune", "origin": "ai-generated", "generator": GEN.format(gen),
                     "method": "onpolicy", "family": "qwen05"})
    print(drop)
    rows = kept + rows
    with open(os.path.join(HERE, "rawmodel.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    write(fit(rows))


if __name__ == "__main__":
    main()
