# preference-tr

- **Pairs:** 10409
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
| rejected_reason | bad_turkish, hallucination, ignores_instruction, over_refusal, rude_or_unhelpful, too_vague, unsafe_compliance, verbose_padding, wrong_fact |
| category, topic | content labels |
| contributor, origin, generator | provenance |

## Methods (filter on the `method` field)
| method | pairs | what it is |
|---|---|---|
| template | 9310 | rule-based pairs with a checkable answer (arithmetic, Turkish casing, alphabet order, plurals, sorting, counting, invented-name calibration) |
| derived | 819 | chosen = an answer from synthetic-instruct-tr, rejected = the same answer with ç ğ ı ö ş ü stripped |
| written | 280 | hand-written pairs, free-form topics |

Template and derived pairs are formulaic. They teach those specific skills and add volume; they do not replace broad written data. Weight or filter by `method` when training.

## Statistics
- Median chosen length: 31 chars, rejected: 31 chars
- Share of pairs where rejected is longer than chosen: 25% overall; by method: template 27%, derived 0%, written 35%. Length alone should not separate chosen from rejected; check this before training.

| Rejected reason | Pairs |
|---|---|
| wrong_fact | 6213 |
| bad_turkish | 2894 |
| hallucination | 742 |
| ignores_instruction | 438 |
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
