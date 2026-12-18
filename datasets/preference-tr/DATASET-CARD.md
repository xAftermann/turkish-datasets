# preference-tr

- **Pairs:** 110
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

## Statistics
- Median chosen length: 125 chars, rejected: 98 chars
- Share of pairs where rejected is longer than chosen: 46% (a model should not learn 'longer = better' or the opposite)

| Rejected reason | Pairs |
|---|---|
| wrong_fact | 22 |
| ignores_instruction | 16 |
| verbose_padding | 15 |
| hallucination | 14 |
| bad_turkish | 13 |
| too_vague | 9 |
| unsafe_compliance | 8 |
| over_refusal | 7 |
| rude_or_unhelpful | 6 |

## Known limits
- Small, single generator, no human review yet. Facts in chosen answers are not independently verified.
- Constructed rejected answers; see above.
- Legal status of model output and the generator's terms are not lawyer-reviewed (see DATA-LICENSE.md).

---
Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
