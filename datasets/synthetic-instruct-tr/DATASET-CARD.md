# synthetic-instruct-tr

> **TR özet:** Türkçe talimat-cevap çiftlerinden oluşan sentetik veriseti.

## Overview
- **Task:** instruction tuning (SFT) / QA
- **Language:** Turkish (tr)
- **Size:** 656 records, 159,662 characters, ~25,870 tokens
- **Format:** JSONL
- **License:** CC-BY-4.0
- **Version:** 0.1.0

## Source & Provenance
- **656 records (100.0%) are AI-generated** (claude-sonnet-5-5). They are marked `origin: ai-generated` with a `generator` field in every record. They are not human-written.
- Copyright in AI output is uncertain in many jurisdictions, and the generator's terms of use may limit using the output to train other models. Check both before training or redistributing.
- Model-generated (claude-sonnet-5-5), not human-written. Legal checks pending.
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
- Instruction length (chars): median 51, max 167
- Response length (chars): median 164, max 905

| Category | Records | Share |
|---|---|---|
| general_qa | 122 | 18.6% |
| reasoning | 73 | 11.1% |
| language_tasks | 70 | 10.7% |
| summarization | 52 | 7.9% |
| creative_writing | 49 | 7.5% |
| classification | 43 | 6.6% |
| information_extraction | 40 | 6.1% |
| closed_qa | 32 | 4.9% |
| brainstorming | 32 | 4.9% |
| safety | 31 | 4.7% |
| coding | 31 | 4.7% |
| open_qa | 28 | 4.3% |
| rewriting | 27 | 4.1% |
| dialogue | 26 | 4.0% |

## Quality Score
**Total: 72.5/100: Grade B**  (scaled: label criterion not applicable)

| Criterion | Max | Score |
|---|---|---|
| License / legal | 20 | 8 |
| Cleanliness | 20 | 20.0 |
| Turkish correctness | 15 | 14.38 |
| Diversity / coverage | 15 | 13.25 |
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
- Under-represented vs. target: dialogue (multi-turn)
- Not exhaustively fact-checked; medical, legal and financial answers are general information only.
- AI-generated parts can contain factual errors, a uniform style, and the generator's own biases.
- Small by pretraining standards; best used for fine-tuning, evaluation of style, or as seed data.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
