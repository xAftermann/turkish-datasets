# Changelog

## Tooling
- 2026-12-18: scoring rubric, `score.py`, `validate.py` (schema, Turkish characters, PII with TC/IBAN/card checksums, duplicates, near-duplicates, AI-style formatting, blocklist), `review.py` (hash-bound human spot-check), `contamination.py`, `build.py` (acceptance + review gates, coverage report), `card.py`, `tdc.py`, test suite.

## Datasets
### preference-tr (draft)
- Full read-through of the 280 written pairs: 17 fixed (a reversed spelling rule for de/da, wrong reason labels, unclear prompts, vague answers). 99 new written pairs: multi-turn, near-miss errors, varied refusals. 379 written, 2,535 onpolicy, 36,772 total, `balanced.jsonl` 7,581.
- Wording corrected: earlier versions of the docs called the `written` pairs "hand-written". They are model-generated like the rest; a person has not written or verified them.
- `pairgen.py` no longer drops derived pairs whose prompt also appears in `onpolicy.jsonl`; `genrejected.py --new` refreshes only what changed.
- New method `onpolicy` (2,137 pairs): rejected = real answers of Qwen2.5-0.5B-Instruct, length-fitted to ours; new reason `weaker_model`. 35,754 pairs total, `balanced.jsonl` 7,087. DPO check: adding them lifts the held-out real-error test from 0.28 to 0.52 and the unseen-skill test from 0.43 to 0.61 (see training/README.md).
- `training/`: leak-free split and a DPO before/after check (Qwen2.5-0.5B, GPU). Result: rule-based patterns are learned, no gain in general Turkish. `balanced.jsonl` now alternates rejected-longer/shorter pairs (4,950 pairs).
- New `family` field (65 rules/sources) and `balanced.jsonl` (4,961 pairs: <=200 per family, <=3,000 per reason, all written pairs) so arithmetic does not dominate training. `prefs.py balanced` command.
- Grown to 33,617 pairs: 27 new rule-based types (squares/roots, gcd/lcm, primes, divisibility, Roman numerals, binary, leap years, KDV, interest, ...), sentence tasks mined from our own synthetic-instruct-tr answers (casing, word/sentence count, first/last word, reversal), and derived pairs (cut-off answers, answers to another question; same prompt may now repeat in derived pairs with the same chosen). New reason `incomplete`. ~69% of pairs are `wrong_fact`; filter by `method`/`rejected_reason`.
- Written pairs 110 -> 280: +170 on harmful-request refusal (rejected goes along, kept vague), over-refusal of harmless safety-adjacent questions, false premises / invented names / real-time questions, and strict instruction following (word limits, format, banned words). Total 10,409.
- Grown to 10,239 pairs with a new `method` field: 110 written, 9,310 rule-based (`pairgen.py`: 20 arithmetic/reasoning types, Turkish casing, alphabet order, plurals, sorting, counting, invented-name calibration), 819 derived (diacritic stripping from synthetic-instruct-tr). Rule-based pairs are formulaic and skew to arithmetic (wrong_fact ~60%); filter by `method`. `prefs.py sample`/`score` added for a 100-row human review sheet.
- 110 model-generated preference pairs with a named flaw per rejected answer. New reason `verbose_padding` and long wrong answers; rejected is longer in 46% of pairs (was 27%). New tool `prefs.py` (`tdc.py prefs check`).

### synthetic-instruct-tr (draft, unreviewed, not a release)
- Draft 4: all 868 records read again, 57 corrected (first aid for cardiac arrest, offside rule, siege length, spelling rules, percent arithmetic, puzzles without a whole-number answer, rhymes that did not rhyme, unit slips). `neptune15.jsonl` adds 107 harder records (debugging, multi-turn with corrections, reading with a trap, crisis and safety answers, rewriting under constraints). Python answers in it were executed. Total 975.
- Draft 2 (2026-12-18): 573 records from 9 files (`neptune.jsonl`, `neptune2.jsonl` ... `neptune9.jsonl`), all model-generated (`claude-sonnet-5-5`). Added coding, reasoning, rewriting and language-task categories.
- Draft 3: `neptune10.jsonl` (83), `neptune11.jsonl` (65) , `neptune12.jsonl` (62) and `neptune13.jsonl` (37: longer reasoned answers, 3-5 turn dialogues, short facts) and `neptune14.jsonl` (48: Turkish grammar, spelling, idioms, proverbs, TR-EN translation): new categories `safety` and `dialogue`, plus long multi-paragraph answers. Total 868.
- Opening variety: instruction starts ("Metne göre", "Python'da", "Metni", "Aşağıdaki") rotated through alternatives in 74 records; meaning unchanged.
- Fixes after external review: record 0467 (Ankara became capital on 13 Oct 1923, Republic declared 29 Oct 1923); difficulty labels redefined and 77 records relabeled; `register` dropped from coding records (not meaningful there); one license (CC BY 4.0) in README, DATA-LICENSE, meta and card; card use-case table no longer marks SFT as unfit; `quality-report.json` no longer stores a temp path.

### community-instruct-tr
- No release yet. Collecting submissions.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
