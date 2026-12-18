# preference-tr

Turkish preference pairs (`prompt`, `chosen`, `rejected`) for DPO and reward models.

- Every record is model-generated (`origin: ai-generated`, `generator`). Not human-written, not human-verified yet.
- `rejected` is written on purpose with one named flaw (`rejected_reason`): wrong_fact, ignores_instruction, bad_turkish, unsafe_compliance, over_refusal, hallucination, rude_or_unhelpful, too_vague. These are constructed flaws, not real model errors.
- Known bias: `chosen` is longer than `rejected` in most pairs. Train with length-controlled settings or add pairs where the longer answer is worse (some exist).
- Check and build: `python tdc.py prefs check datasets/preference-tr` (writes `data.jsonl`, `stats.json`, `DATASET-CARD.md`).
- Licence: CC BY 4.0, credit our Discord (see [DATA-LICENSE.md](../../DATA-LICENSE.md)). Generator terms and copyright of model output are not lawyer-reviewed.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
