# preference-tr

- **Pairs:** 35754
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
| template | 29431 | rule-based pairs with a checkable answer (arithmetic, Turkish casing, alphabet order, plurals, sorting, counting, invented-name calibration) |
| derived | 3906 | chosen = an answer from synthetic-instruct-tr, rejected = the same answer with ç ğ ı ö ş ü stripped |
| onpolicy | 2137 | chosen = our answer (synthetic-instruct-tr or hand-written pair), rejected = a real answer of a small open model (Qwen2.5-0.5B-Instruct, Apache-2.0), not constructed |
| written | 280 | hand-written pairs, free-form topics |

Template and derived pairs are formulaic. They teach those specific skills and add volume; they do not replace broad written data. Weight or filter by `method` when training.

## Families
66 families (the rule or source a pair came from, field `family`). The biggest ones: offtopic 2521, qwen05 2137, upper 1804, lower 1590, fake 1500, wordcount 1200. `python tdc.py prefs balanced <folder> [cap]` writes `balanced.jsonl` with at most `cap` pairs per family (default 200) and all written pairs, and at most 3,000 pairs per `rejected_reason`, so no single rule dominates training.

## Statistics
- Median chosen length: 35 chars, rejected: 34 chars
- Share of pairs where rejected is longer than chosen: 33% overall; by method: template 32%, derived 32%, written 35%, onpolicy 54%. Length alone should not separate chosen from rejected; check this before training.

| Rejected reason | Pairs |
|---|---|
| wrong_fact | 23234 |
| bad_turkish | 5188 |
| ignores_instruction | 2965 |
| weaker_model | 2137 |
| hallucination | 1542 |
| incomplete | 566 |
| unsafe_compliance | 39 |
| over_refusal | 34 |
| too_vague | 19 |
| rude_or_unhelpful | 15 |
| verbose_padding | 15 |

## Known limits
- Small, single generator, no human review yet. Facts in chosen answers are not independently verified.
- Constructed rejected answers; see above.
- Legal status of model output and the generator's terms are not lawyer-reviewed (see DATA-LICENSE.md).

---
Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
