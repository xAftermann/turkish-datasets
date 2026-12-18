# synthetic-instruct-tr

> **TR özet:** Türkçe talimat-cevap çiftleri.

## Overview
- **Task:** instruction tuning (SFT) / QA
- **Language:** Turkish (tr)
- **Size:** 292 records, 64,814 characters, ~11,026 tokens
- **Format:** JSONL
- **License:** TBD (owner decision pending)
- **Version:** 0.1.0

## Source & Provenance
- **292 records (100.0%) are AI-generated** (claude-sonnet-5-5). They are marked `origin: ai-generated` with a `generator` field in every record. They are not human-written.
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
- Response length (chars): median 156, max 370

| Category | Records | Share |
|---|---|---|
| general_qa | 50 | 17.1% |
| reasoning | 36 | 12.3% |
| language_tasks | 32 | 11.0% |
| summarization | 26 | 8.9% |
| creative_writing | 23 | 7.9% |
| classification | 22 | 7.5% |
| information_extraction | 22 | 7.5% |
| closed_qa | 21 | 7.2% |
| rewriting | 19 | 6.5% |
| brainstorming | 16 | 5.5% |
| coding | 15 | 5.1% |
| open_qa | 10 | 3.4% |

## Quality Score
**Total: 61.5/100: Grade C**  (scaled: label criterion not applicable)

| Criterion | Max | Score |
|---|---|---|
| License / legal | 20 | 0 |
| Cleanliness | 20 | 20.0 |
| Turkish correctness | 15 | 14.28 |
| Diversity / coverage | 15 | 12.03 |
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
