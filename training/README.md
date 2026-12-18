# training

Small DPO check of preference-tr. (xafterman · woldan · xaeonn · wno91x)

- `genrejected.py` makes the `onpolicy` pairs (a small open model answers, our answer is chosen); `rawmodel.jsonl` holds its unfitted answers.
- `split.py` builds a leak-free split: `trainset.jsonl` (3,269 pairs), `trainset-nomodel.jsonl` (the same without onpolicy pairs, 1,490) and four test sets whose prompts are never trained on:
  `test-written` (80 hand-written), `test-seen` (100 rule pairs from trained families), `test-unseen` (100, four families held out: leap, roman, ctof, gcd), `test-model` (100 onpolicy pairs, real model errors).
- `dpocheck.py [model] [epochs] [lr] [trainset]` trains LoRA-DPO with a plain loop and prints, before and after, how often the model gives the chosen answer a higher probability than the rejected one (per-token mean).
- `dpotest.py`, `subset.py`, `train.jsonl`, `eval.jsonl`: an earlier, simpler smoke test (trl), not used for the numbers below.

Qwen2.5-0.5B-Instruct, AMD RX 9070 (ROCm), lr 1e-5, 1 epoch, one run each. Test sets have 80-100 pairs, so differences of a few points are noise.

| test set | before | trained without onpolicy | trained with onpolicy |
|---|---|---|---|
| written (80) | 0.54 | 0.65 | 0.70 |
| seen families (100) | 0.56 | 0.71 | 0.73 |
| unseen families (100) | 0.43 | 0.57 | 0.61 |
| real model errors (100) | 0.28 | 0.30 | 0.52 |

What this says: the real-error pairs are what moves the real-error test (0.30 to 0.52); the rule-based pairs alone do not transfer to it. On the written test set "longer answer wins" alone scores 0.675, so that column is not clean.
What it does not say: that the model writes better Turkish. After training, free-form answers got more direct (the capital question is now answered correctly as Ankara) but several other answers are short and incoherent; a 0.5B model needs supervised training first, and the test sets are our own data, judged by the same style of answer. A higher-capacity model, SFT before DPO and independent human review are the next steps.
Earlier 5e-5, 2-epoch run on the previous split: the model's free-form Turkish got worse (broken sentences), which is why 1e-5 is used.
