# Quality Rubric (100 points)

Auto = computed by `score.py`. Manual = filled in `meta.json` by a reviewer.

| Criterion | Max | Type | How it is scored |
|---|---|---|---|
| License / legal | 20 | Manual | Third-party sources: 20 CC0/MIT/Apache-2.0/CC-BY; 16 CC-BY-SA; 8 non-commercial (CC-BY-NC); 0 unknown (never published). Own data (`rights_basis: contributor-assignment` in meta.json): 20 only if `acceptances_complete` and `agreement_lawyer_reviewed` are both true, otherwise 8. |
| Cleanliness | 20 | Auto | Penalties for empty/too-short records, mojibake, HTML remnants, PII (email/phone), URL-only records, control characters. |
| Turkish correctness | 15 | Auto | Share of records that look Turkish (Turkish stopwords + ç ğ ı ö ş ü presence), minus mojibake. |
| Diversity / coverage | 15 | Auto | Unique-token ratio, length spread, unique-record ratio. |
| Label quality | 15 | Auto + Manual | Label balance (auto, 7) + annotation agreement / spot-check accuracy (manual, 8). Unlabeled datasets: criterion redistributed as `n/a` and total scaled to 100. |
| Dedup / contamination | 10 | Auto + Manual | Exact duplicate rate (auto, 6) + benchmark overlap check (manual, 4). |
| Documentation | 5 | Manual | Dataset card complete, schema documented, source cited. |

## Grades
| Grade | Score |
|---|---|
| A | ≥ 85 |
| B | ≥ 70 |
| C | ≥ 55 |
| D | < 55 (not recommended) |

## Use-case matching rules
| Use case | Requires |
|---|---|
| Pretraining | ≥ 1M tokens, Cleanliness ≥ 15, no labels needed |
| SFT | instruction/response fields, Cleanliness ≥ 14 |
| DPO/RLHF | chosen/rejected fields |
| Classification | label field, ≥ 3 samples per class, Label quality ≥ 10 |
| QA | question/context/answer fields |
| Translation | tr + en aligned fields |
| ASR/TTS | audio + transcript |
| Embedding/retrieval | query/document pairs or long clean text |
| Evaluation | License ≥ 16, Dedup ≥ 8, human-verified labels |

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
