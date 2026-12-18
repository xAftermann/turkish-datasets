# preference-tr

Turkish preference pairs (`prompt`, `chosen`, `rejected`) for DPO and reward models.

- Every record is model-generated (`origin: ai-generated`, `generator`). Not human-written, not human-verified yet.
- `rejected` is written on purpose with one named flaw (`rejected_reason`): wrong_fact, ignores_instruction, bad_turkish, unsafe_compliance, over_refusal, hallucination, rude_or_unhelpful, too_vague, verbose_padding. These are constructed flaws, not real model errors.
- Methods (field `method`): `written` 280 hand-written pairs (safety refusals and over-refusals, invented-name/real-time calibration, instruction following), `template` ~9,300 rule-based pairs with a checkable answer, `derived` ~800 pairs where rejected is a synthetic-instruct-tr answer with ç ğ ı ö ş ü stripped. Template and derived pairs are formulaic: they add volume for specific skills (arithmetic, Turkish casing i/ı, alphabet order, plurals, sorting, counting, "I don't know" for invented names). They do not replace broad written data, so filter or weight by `method`.
- Rebuild: `python tdc.py pairgen datasets/preference-tr` (fixed seed) then `python tdc.py prefs check datasets/preference-tr`. Human review sheet: `python tdc.py prefs sample datasets/preference-tr 100` (see reviews/HOW-TO-FILL.md).
- Length balance (written pairs only): `rejected` is longer than `chosen` in about 35% of the written pairs, 27% of template pairs and 0% of derived pairs (same length). Check the length distribution before training.
- Check and build: `python tdc.py prefs check datasets/preference-tr` (writes `data.jsonl`, `stats.json`, `DATASET-CARD.md`).
- Licence: CC BY 4.0, credit our Discord (see [DATA-LICENSE.md](../../DATA-LICENSE.md)). Generator terms and copyright of model output are not lawyer-reviewed.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
