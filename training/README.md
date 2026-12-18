# training

Small DPO check of preference-tr. (xafterman · woldan · xaeonn · wno91x)

- `split.py` builds a leak-free split: `trainset.jsonl` (1,493 pairs) and three test sets that were never trained on:
  `test-written` (80 hand-written), `test-seen` (100, rule families that are in training), `test-unseen` (100, four families held out: leap, roman, ctof, gcd).
- `dpocheck.py [model] [epochs] [lr]` trains LoRA-DPO with a plain loop and prints, before and after, how often the model gives the chosen answer a higher probability than the rejected one (per-token mean).
- `dpotest.py`, `subset.py`, `train.jsonl`, `eval.jsonl`: an earlier, simpler smoke test (trl), not used for the numbers below.

Result with Qwen2.5-0.5B-Instruct on an AMD RX 9070 (ROCm), one run each, 100-pair test sets, so differences of a few points are noise:

| test set | before | lr 5e-5, 2 epochs | lr 1e-5, 1 epoch |
|---|---|---|---|
| written (80) | 0.54 | 0.71 | 0.65 |
| seen families (100) | 0.56 | 0.78 | 0.69 |
| unseen families (100) | 0.44 | 0.45 | 0.55 |

At 5e-5 the model's free-form Turkish got worse (broken sentences); at 1e-5 it stayed as it was, with no visible improvement in answers.
On the written test set, "longer answer wins" alone scores 0.675. Conclusion: the data teaches the rule-based patterns it contains; it does not yet show an improvement in general Turkish. More varied hand-written pairs are needed.
