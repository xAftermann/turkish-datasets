# preference-tr

Turkish preference pairs (`prompt`, `chosen`, `rejected`) for DPO and reward models.

- Every record is model-generated (`origin: ai-generated`, `generator`). Not human-written, not human-verified yet.
- `rejected` is written on purpose with one named flaw (`rejected_reason`): wrong_fact, ignores_instruction, bad_turkish, unsafe_compliance, over_refusal, hallucination, rude_or_unhelpful, too_vague, verbose_padding. These are constructed flaws, not real model errors.
- Length balance: `rejected` is longer than `chosen` in about 46% of pairs (`verbose_padding` and long wrong answers), so length alone does not separate them. Still a small set; length-controlled training is safer.
- Check and build: `python tdc.py prefs check datasets/preference-tr` (writes `data.jsonl`, `stats.json`, `DATASET-CARD.md`).
- Licence: CC BY 4.0, credit our Discord (see [DATA-LICENSE.md](../../DATA-LICENSE.md)). Generator terms and copyright of model output are not lawyer-reviewed.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
