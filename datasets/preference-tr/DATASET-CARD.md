# preference-tr

- **Pairs:** 36772
- **License:** CC-BY-4.0
- **Language:** Turkish (tr)
- **Task:** preference tuning (DPO / reward models)
- **Origin:** every record is `ai-generated` (generator in each record). Not human-written, not human-verified yet.

## What the rejected answers are
The `rejected` text is written on purpose with one specific flaw (`rejected_reason`). It is NOT a sample of real model mistakes, so a model trained on it learns to avoid these constructed flaws, which can differ from its own errors.

## Fields
| Field | Description |
|---|---|
| id | handle-0001 style id |
| prompt | user request (may hold earlier turns) |
| chosen | preferred answer |
| rejected | answer with the flaw named in rejected_reason |
| rejected_reason | bad_turkish, hallucination, ignores_instruction, incomplete, over_refusal, rude_or_unhelpful, too_vague, unsafe_compliance, verbose_padding, weaker_model, wrong_fact |
| category, topic | content labels |
| contributor, origin, generator | provenance |

## Methods (filter on the `method` field)
| method | pairs | what it is |
|---|---|---|
| template | 29470 | rule-based pairs with a checkable answer (arithmetic, Turkish casing, alphabet order, plurals, sorting, counting, invented-name calibration) |
| derived | 4388 | chosen = an answer from synthetic-instruct-tr, rejected = the same answer with ç ğ ı ö ş ü stripped |
| onpolicy | 2535 | chosen = our answer (synthetic-instruct-tr or a written pair), rejected = a real answer of a small open model (Qwen2.5-0.5B-Instruct, Apache-2.0), not constructed |
| written | 379 | pairs written one by one by the model (not by a rule), free-form topics |

Template and derived pairs are formulaic. They teach those specific skills and add volume; they do not replace broad written data. Weight or filter by `method` when training.

## Families
66 families (the rule or source a pair came from, field `family`). The biggest ones: offtopic 2844, qwen05 2535, upper 1802, lower 1586, fake 1500, wordcount 1200. `python tdc.py prefs balanced <folder> [cap]` writes `balanced.jsonl` with at most `cap` pairs per family (default 200) and all written pairs, and at most 3,000 pairs per `rejected_reason`, so no single rule dominates training.

## Statistics
- Median chosen length: 36 chars, rejected: 34 chars
- Share of pairs where rejected is longer than chosen: 33% overall; by method: template 32%, derived 33%, written 37%, onpolicy 54%. Length alone should not separate chosen from rejected; check this before training.

| Rejected reason | Pairs |
|---|---|
| wrong_fact | 23316 |
| bad_turkish | 5290 |
| ignores_instruction | 3300 |
| weaker_model | 2535 |
| hallucination | 1553 |
| incomplete | 624 |
| unsafe_compliance | 49 |
| over_refusal | 43 |
| too_vague | 23 |
| rude_or_unhelpful | 20 |
| verbose_padding | 19 |

## Known limits
- Small, single generator, no human review yet. Facts in chosen answers are not independently verified.
- Constructed rejected answers; see above.
- Legal status of model output and the generator's terms are not lawyer-reviewed (see DATA-LICENSE.md).

---
Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
