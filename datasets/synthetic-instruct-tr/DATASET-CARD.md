# synthetic-instruct-tr

> **TR özet:** Türkçe talimat-cevap çiftlerinden oluşan sentetik veriseti.

## Overview
- **Task:** instruction tuning (SFT) / QA
- **Language:** Turkish (tr)
- **Size:** 975 records, 259,391 characters, ~42,006 tokens
- **Format:** JSONL + Parquet
- **License:** CC-BY-4.0
- **Version:** 0.1.0

## Source & Provenance
- **975 records (100.0%) are AI-generated** (claude-opus-5-5, claude-sonnet-5-5). They are marked `origin: ai-generated` with a `generator` field in every record. They are not human-written.
- Copyright in AI output is uncertain in many jurisdictions, and the generator's terms of use may limit using the output to train other models. Check both before training or redistributing.
- Model-generated (claude-sonnet-5-5, claude-opus-5-5), not human-written. Legal checks pending.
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
- Instruction length (chars): median 53, max 213
- Response length (chars): median 183, max 905

| Category | Records | Share |
|---|---|---|
| general_qa | 151 | 15.5% |
| language_tasks | 114 | 11.7% |
| reasoning | 90 | 9.2% |
| dialogue | 85 | 8.7% |
| safety | 71 | 7.3% |
| creative_writing | 69 | 7.1% |
| summarization | 65 | 6.7% |
| classification | 60 | 6.2% |
| information_extraction | 53 | 5.4% |
| coding | 46 | 4.7% |
| closed_qa | 45 | 4.6% |
| open_qa | 44 | 4.5% |
| brainstorming | 44 | 4.5% |
| rewriting | 38 | 3.9% |

## Quality Score
**Total: 73.0/100: Grade B**  (scaled: label criterion not applicable)

| Criterion | Max | Score |
|---|---|---|
| License / legal | 20 | 8 |
| Cleanliness | 20 | 20.0 |
| Turkish correctness | 15 | 14.48 |
| Diversity / coverage | 15 | 13.53 |
| Label quality | 15 | n/a |
| Dedup / contamination | 10 | 6.0 |
| Documentation | 5 | 0.0 |

**Pending manual inputs (score is provisional):** benchmark_overlap_checked, legal checks missing: agreement_lawyer_reviewed, ai_terms_reviewed (license points capped at 8), documentation_score

Machine-readable: `quality-report.json`, `coverage.json`

## Recommended Use
| Use case | Fit | Why |
|---|---|---|
| Pretraining | ❌ | Needs millions of tokens of plain text; this set is small and instruction-shaped. |
| Instruction tuning (SFT) | ✅ | Instruction + response pairs with metadata; needs a clean-enough set (cleanliness score 14+). |
| Preference (DPO/RLHF) | ❌ | Needs chosen/rejected pairs; not present. |
| Classification | ❌ | Needs a task label field; `category` is a task type, not a target label. |
| QA / reading comprehension | ⚠️ | Only some categories are question answering; fields are instruction/response, not question/answer. |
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
