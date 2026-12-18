# synthetic-instruct-tr

> **TR özet:** Türkçe talimat-cevap çiftleri.

## Overview
- **Task:** instruction tuning (SFT) / QA
- **Language:** Turkish (tr)
- **Size:** 466 records, 102,967 characters, ~17,034 tokens
- **Format:** JSONL
- **License:** TBD (owner decision pending)
- **Version:** 0.1.0

## Source & Provenance
- **466 records (100.0%) are AI-generated** (claude-sonnet-5-5). They are marked `origin: ai-generated` with a `generator` field in every record. They are not human-written.
- Copyright in AI output is uncertain in many jurisdictions, and the generator's terms of use may limit using the output to train other models. Check both before training or redistributing.
- Processing: automated validation (schema, Turkish characters, personal data, duplicates) (no human spot-check done yet), merge, quality scoring.

## Schema
| Field | Type | Description |
|---|---|---|
| id | string | Unique record id |
| instruction | string | Task or question |
| input | string | Optional context |
| response | string | Answer |
| category | string | Task type |
| topic | string? | Subject area |
| difficulty | string? | easy / medium / hard |
| register | string? | formal / informal |
| contributor | string | Handle or `anonymous` |
| origin | string | `human` or `ai-generated` |
| generator | string? | Model name for ai-generated records |

## Statistics
- Instruction length (chars): median 52, max 167
- Response length (chars): median 156, max 445

| Category | Records | Share |
|---|---|---|
| general_qa | 95 | 20.4% |
| language_tasks | 57 | 12.2% |
| reasoning | 56 | 12.0% |
| summarization | 42 | 9.0% |
| classification | 35 | 7.5% |
| information_extraction | 34 | 7.3% |
| creative_writing | 34 | 7.3% |
| closed_qa | 26 | 5.6% |
| coding | 26 | 5.6% |
| brainstorming | 24 | 5.2% |
| rewriting | 20 | 4.3% |
| open_qa | 17 | 3.6% |

## Quality Score
**Total: 61.8/100: Grade C**  (scaled: label criterion not applicable)

| Criterion | Max | Score |
|---|---|---|
| License / legal | 20 | 0 |
| Cleanliness | 20 | 20.0 |
| Turkish correctness | 15 | 14.32 |
| Diversity / coverage | 15 | 12.25 |
| Label quality | 15 | n/a |
| Dedup / contamination | 10 | 6.0 |
| Documentation | 5 | 0.0 |

**Pending manual inputs (score is provisional):** benchmark_overlap_checked, license (unknown/unlisted => 0, do NOT publish), documentation_score

Machine-readable: `quality-report.json`, `coverage.json`

## Recommended Use
| Use case | Fit | Why |
|---|---|---|
| Pretraining | ❌ | Needs millions of tokens of plain text; this set is small and instruction-shaped. |
| Instruction tuning (SFT) | ❌ | Instruction + response pairs with metadata. |
| Preference (DPO/RLHF) | ❌ | Needs chosen/rejected pairs; not present. |
| Classification | ❌ | Needs a task label field; `category` is a task type, not a target label. |
| QA / reading comprehension | ❌ | Contains question/answer style records in several categories. |
| Translation | ❌ | Turkish only, no aligned English. |
| ASR / TTS | ❌ | Text only, no audio. |
| Embedding / retrieval | ❌ | No query/document pairs; too small for text-only use. |
| Evaluation / benchmark | ❌ | Needs human-verified labels and a clean benchmark overlap check. |

## Known Limitations & Biases
- Not exhaustively fact-checked; medical, legal and financial answers are general information only.
- AI-generated parts can contain factual errors, a uniform style, and the generator's own biases.
- Small by pretraining standards; best used for fine-tuning, evaluation of style, or as seed data.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
