# preference-tr

Turkish preference pairs (`prompt`, `chosen`, `rejected`) for DPO and reward models.

- Every record is model-generated (`origin: ai-generated`, `generator`). Not human-written, not human-verified yet.
- `rejected` is written on purpose with one named flaw (`rejected_reason`): wrong_fact, ignores_instruction, bad_turkish, unsafe_compliance, over_refusal, hallucination, rude_or_unhelpful, too_vague, verbose_padding. These are constructed flaws, not real model errors.
- Methods (field `method`): `written` 280 hand-written pairs (safety refusals and over-refusals, invented-name/real-time calibration, instruction following); `template` ~29,400 rule-based pairs with a checkable answer (47 arithmetic/reasoning types, Turkish casing i/ı on sentences, alphabet order, plurals, sorting, word/sentence counting, first/last word, word reversal, Roman numerals, binary, leap years, invented-name calibration); `derived` ~3,900 pairs built from our own synthetic-instruct-tr answers (diacritics stripped, answer cut off, or answer to a different question). Template and derived pairs are formulaic: they add volume for specific skills and do not replace broad written data. About 69% of all pairs are `wrong_fact` (mostly arithmetic). Filter or weight by `method` and `rejected_reason` when training.
- Legal basis: every text in this dataset was written by us or produced by our own scripts. No third-party dataset, benchmark item, book, website or licensed project is copied into it. Person names in invented-fact answers are random generic combinations and refer to nobody. Copyright status of model-generated text and the generator's terms are not yet reviewed by a lawyer (see DATA-LICENSE.md).
- `balanced.jsonl` (4,961 pairs): the training-ready mix. At most 200 pairs per `family` (65 families, the rule or source of a pair), at most 3,000 per `rejected_reason`, all 280 written pairs kept. Still 61% `wrong_fact`; `python tdc.py prefs balanced datasets/preference-tr [cap]` rebuilds it with another cap. `data.jsonl` keeps everything.
- Rebuild: `python tdc.py pairgen datasets/preference-tr` (fixed seed) then `python tdc.py prefs check datasets/preference-tr`. Human review sheet: `python tdc.py prefs sample datasets/preference-tr 100` (see reviews/HOW-TO-FILL.md).
- Length balance (written pairs only): `rejected` is longer than `chosen` in about 35% of the written pairs, 27% of template pairs and 0% of derived pairs (same length). Check the length distribution before training.
- Check and build: `python tdc.py prefs check datasets/preference-tr` (writes `data.jsonl`, `stats.json`, `DATASET-CARD.md`).
- Licence: CC BY 4.0, credit our Discord (see [DATA-LICENSE.md](../../DATA-LICENSE.md)). Generator terms and copyright of model output are not lawyer-reviewed.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
