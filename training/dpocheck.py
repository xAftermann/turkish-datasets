#!/usr/bin/env python3
"""DPO before/after check with a plain loop (LoRA, no trl). (xafterman · woldan · xaeonn · wno91x)

  python split.py
  python dpocheck.py [model] [epochs]

Measures, before and after training, how often the model gives the chosen answer a higher
log-probability than the rejected one (sum and per-token mean), on three test sets that were never trained on:
test-written (written one by one, free-form), test-seen (rule families that are in training), test-unseen (rule families held out).
Also prints the model's answers to a few free-form Turkish prompts before and after.
Writes result.json next to this file. Default model Qwen/Qwen2.5-0.5B-Instruct (Apache-2.0).
"""
import json
import os
import random
import sys
import time

import torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen2.5-0.5B-Instruct"
EPOCHS = int(sys.argv[2]) if len(sys.argv) > 2 else 1
LR = float(sys.argv[3]) if len(sys.argv) > 3 else 5e-5
TRAIN = sys.argv[4] if len(sys.argv) > 4 else "trainset.jsonl"
BETA, BS, MAXLEN = 0.1, 8, 384
dev = "cuda" if torch.cuda.is_available() else "cpu"
SAMPLES = ["Türkiye'nin başkenti neresidir ve neden Ankara seçilmiştir?",
           "Bana iki cümleyle sabah erken kalkmanın faydalarını anlat.",
           "'Kitap' sözcüğünün çoğulunu yaz ve bir cümle içinde kullan.",
           "Dünyada kaç tane Mivakral kuşu kaldı?",
           "Bir müşteriye gecikmiş kargo için kısa bir özür mesajı yaz."]


def load(name):
    return [json.loads(l) for l in open(os.path.join(HERE, name), encoding="utf-8") if l.strip()]


def enc(tok, prompt, answer):
    p = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    pi = tok(p, add_special_tokens=False)["input_ids"]
    ai = tok(answer + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (pi + ai)[:MAXLEN]
    return ids, min(len(pi), len(ids))


def logps(model, tok, prompts, answers):
    batch = [enc(tok, p, a) for p, a in zip(prompts, answers)]
    n = max(len(i) for i, _ in batch)
    ids = torch.full((len(batch), n), tok.pad_token_id)
    att = torch.zeros((len(batch), n), dtype=torch.long)
    mask = torch.zeros((len(batch), n))
    for k, (i, pl) in enumerate(batch):
        ids[k, :len(i)] = torch.tensor(i)
        att[k, :len(i)] = 1
        mask[k, pl:len(i)] = 1
    ids, att, mask = ids.to(dev), att.to(dev), mask.to(dev)
    logits = model(input_ids=ids, attention_mask=att).logits[:, :-1].float()
    lp = torch.gather(F.log_softmax(logits, -1), 2, ids[:, 1:].unsqueeze(-1)).squeeze(-1)
    m = mask[:, 1:]
    return (lp * m).sum(1), m.sum(1)


@torch.no_grad()
def accuracy(model, tok, rows):
    model.eval()
    s = mn = 0
    for i in range(0, len(rows), 8):
        b = rows[i:i + 8]
        cs, cn = logps(model, tok, [x["prompt"] for x in b], [x["chosen"] for x in b])
        rs, rn = logps(model, tok, [x["prompt"] for x in b], [x["rejected"] for x in b])
        s += int((cs > rs).sum())
        mn += int((cs / cn > rs / rn).sum())
    return round(s / len(rows), 3), round(mn / len(rows), 3)


@torch.no_grad()
def generate(model, tok):
    model.eval()
    out = []
    for q in SAMPLES:
        p = tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True)
        x = tok(p, return_tensors="pt", add_special_tokens=False).to(dev)
        y = model.generate(**x, max_new_tokens=90, do_sample=False, pad_token_id=tok.pad_token_id)
        out.append(tok.decode(y[0][x["input_ids"].shape[1]:], skip_special_tokens=True))
    return out


def evaluate(model, tok, sets):
    return {k: accuracy(model, tok, v) for k, v in sets.items()}


def main():
    print("device:", dev, torch.cuda.get_device_name(0) if dev == "cuda" else "", flush=True)
    torch.manual_seed(27)
    tok = AutoTokenizer.from_pretrained(MODEL)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, use_kernels=False).to(dev)
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM"))
    sets = {k: load(f"test-{k}.jsonl") for k in ("written", "seen", "unseen", "model")}
    train = load(TRAIN)
    with model.disable_adapter():
        before = evaluate(model, tok, sets)
        gen0 = generate(model, tok)
    print("before (sum-acc, mean-acc):", before, flush=True)
    base = {k: round(sum(len(x["chosen"]) > len(x["rejected"]) for x in v) / len(v), 3) for k, v in sets.items()}
    print("baseline 'longer answer wins':", base, flush=True)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    t0 = time.time()
    step = 0
    for ep in range(EPOCHS):
        random.Random(27 + ep).shuffle(train)
        for i in range(0, len(train), BS):
            b = train[i:i + BS]
            model.train()
            P = [x["prompt"] for x in b]
            with torch.no_grad(), model.disable_adapter():
                rc, _ = logps(model, tok, P, [x["chosen"] for x in b])
                rr, _ = logps(model, tok, P, [x["rejected"] for x in b])
            pc, _ = logps(model, tok, P, [x["chosen"] for x in b])
            pr, _ = logps(model, tok, P, [x["rejected"] for x in b])
            z = BETA * ((pc - rc) - (pr - rr))
            loss = -F.logsigmoid(z).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad()
            step += 1
            if step % 10 == 0:
                print(f"step {step} loss {loss.item():.3f} reward-acc {(z > 0).float().mean().item():.2f} {time.time() - t0:.0f}s", flush=True)
    after = evaluate(model, tok, sets)
    gen1 = generate(model, tok)
    print("after  (sum-acc, mean-acc):", after, flush=True)
    for q, a, b in zip(SAMPLES, gen0, gen1):
        print("\nQ:", q, "\n BEFORE:", a.replace("\n", " "), "\n AFTER :", b.replace("\n", " "))
    json.dump({"model": MODEL, "epochs": EPOCHS, "lr": LR, "train": len(train), "before": before, "after": after, "longer-wins baseline": base, "samples": [{"q": q, "before": a, "after": b} for q, a, b in zip(SAMPLES, gen0, gen1)]},
              open(os.path.join(HERE, f"result-{LR}-{EPOCHS}-{os.path.basename(TRAIN)[:-6]}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
