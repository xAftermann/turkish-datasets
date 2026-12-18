# Quality Guide

**TR özet:** İyi bir kayıt: net bir talimat, doğru ve işe yarar bir cevap, düzgün Türkçe. Aşağıdaki hedeflere göre yazarsan veriseti hem puan hem de eğitim değeri olarak yükselir.

*(The examples below are illustrations for this guide only. They are not dataset records.)*

## What a good record looks like
- **Instruction is clear and self-contained.** Someone who sees only the instruction understands the task.
- **Response is correct, complete, and the right length.** A factual question gets a factual answer. A brainstorm gets several real ideas.
- **Natural Turkish.** Spelling, punctuation, suffixes (-de/-da, -ki, -mi) and Turkish characters are correct.
- **Real knowledge or real skill.** Write about things you actually know.
- **Variety.** Different phrasing, different lengths, different tones. Avoid starting every instruction the same way.

## Before / after (illustration)

| Weak | Better |
|---|---|
| Instruction: `Bilgisayar` / Response: `Bilgisayar bir cihazdır.` | Instruction: `Bilgisayarın RAM'i ile depolama alanı arasındaki fark nedir?` / Response: a short, correct explanation in your own words |
| Response copied from a website | Response written from your own understanding |
| `cok guzel` (no Turkish characters) | `çok güzel` |
| Response with emojis, bold headings and 8 bullets | Plain sentences, a short list only if the task needs one |

## Do not
- Copy from the web, books, Wikipedia, other datasets, or classmates.
- Use AI tools or machine translation, even "just to fix the wording". (This applies to `community-instruct-tr`. The separate `synthetic-instruct-tr` dataset is model-generated on purpose and every record is labeled `origin: ai-generated`.)
- Include real people's private data.
- Write medical, legal or financial advice you are not sure about. Mark it as general information, or skip it.
- Pad the response to look longer.

## Optional fields (help coverage, strongly encouraged)
| Field | Values |
|---|---|
| topic | daily_life, health, education, technology, law_government, history, geography, culture_arts, sports, food, business_economy, science, nature, language_grammar, other |
| difficulty | easy, medium, hard |
| register | formal, informal |

## Coverage targets (for the first release, ~3,000 records)
| Dimension | Target |
|---|---|
| general_qa + open_qa + closed_qa | ~30% |
| classification + information_extraction | ~15% |
| summarization | ~10% |
| brainstorming + creative_writing | ~15% |
| reasoning (step-by-step) | ~10% |
| rewriting + language_tasks (Turkish-specific) | ~15% |
| coding | ~5% |
| Any single topic | at most 20% |
| difficulty | easy ~30%, medium ~45%, hard ~25% |
| register | formal ~60%, informal ~40% |
| Any single contributor | at most 15% of the final set (keeps style diverse) |

`build.py` prints how far the current data is from these targets, so maintainers can ask for what is missing.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun

## Difficulty labels
- `easy`: one step, one fact or a short transformation (a lookup, a one-line rewrite, a simple count).
- `medium`: two or three steps, or a short explanation is needed (typical summaries, extraction, basic code).
- `hard`: three or more reasoning steps, an open-ended synthesis, or code with edge cases. Length of the answer is not difficulty.
`register` (formal/informal) is only for natural-language text; leave it out for code.
