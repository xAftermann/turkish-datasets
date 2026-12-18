# <Dataset Name>

> **TR özet:** <1-2 cümle Türkçe açıklama>

## Overview
- **Task:** <instruction-tuning | classification | NER | translation | pretraining | ASR | ...>
- **Language:** Turkish (tr) <+ English if parallel>
- **Size:** <N records, X MB>
- **Format:** JSONL + Parquet
- **License:** <SPDX id, e.g. CC-BY-4.0>
- **Version:** 0.1.0

## Source & Provenance
- **Original source(s):** <name + URL>
- **Source license:** <SPDX id + link to license text>
- **Collection date:** <YYYY-MM-DD>
- **Processing steps:** <NFC normalization, mojibake fix, dedup, PII filter, ...>

## Schema
| Field | Type | Description |
|---|---|---|
| id | string | Unique record id |
| text | string | ... |

## Quality Score
**Total: <score>/100 — Grade <A/B/C/D>**

| Criterion | Max | Score | Notes |
|---|---|---|---|
| License / legal | 20 | | |
| Cleanliness | 20 | | |
| Turkish correctness | 15 | | |
| Diversity / coverage | 15 | | |
| Label quality | 15 | | |
| Dedup / contamination | 10 | | |
| Documentation | 5 | | |

Full machine-readable report: `quality-report.json`

## Recommended Use
| Use case | Fit | Why |
|---|---|---|
| Pretraining | ✅ / ⚠️ / ❌ | |
| Instruction tuning (SFT) | | |
| Preference (DPO/RLHF) | | |
| Classification | | |
| QA / reading comprehension | | |
| Translation | | |
| ASR / TTS | | |
| Embedding / retrieval | | |
| Evaluation / benchmark | | |

## Known Limitations & Biases
- <...>

## Citation / Attribution
<Original source citation>

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
