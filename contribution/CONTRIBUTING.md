# Contributing: Community Instruction Dataset (TR)

**TR özet:** Kendi cümlelerinle talimat-cevap çiftleri yaz, JSONL olarak gönder. Kopya, yapay zekâ çıktısı ve kişisel veri yasak. Göndererek [sözleşmeyi](CONTRIBUTOR-AGREEMENT.md) kabul edersin; haklar Projeye devredilir.

## Rules
1. Write everything yourself. **No copying, no AI-generated text, no machine translation.**
2. No personal data of real private people.
3. One record per line (JSONL), UTF-8.
4. Natural, correct Turkish. Use proper characters (ç ğ ı İ ö ş ü).
5. Read and accept [CONTRIBUTOR-AGREEMENT.md](CONTRIBUTOR-AGREEMENT.md).

## Record format
```json
{"id": "xafterman-0001",
 "instruction": "…",
 "input": "",
 "response": "…",
 "category": "general_qa",
 "topic": "food",
 "difficulty": "easy",
 "register": "informal",
 "contributor": "your-handle",
 "original_work": true,
 "agreement": "v0.1"}
```

| Field | Required | Notes |
|---|---|---|
| id | yes | `<contributor>-<number>`, unique |
| instruction | yes | 10–1000 chars |
| input | no | extra context, may be empty |
| response | yes | 10–4000 chars |
| category | yes | `general_qa`, `open_qa`, `closed_qa`, `classification`, `summarization`, `information_extraction`, `brainstorming`, `creative_writing`, `reasoning`, `rewriting`, `language_tasks`, `coding` |
| topic, difficulty, register | no (encouraged) | see [QUALITY-GUIDE.md](QUALITY-GUIDE.md) |
| contributor | yes | your handle |
| original_work | yes | must be `true` |
| agreement | yes | must be `"v0.1"` |

## How to submit
1. Open a **ticket** on our Discord: https://discord.gg/6dAdB9UCun
2. Accept the agreement in the ticket form (the ticket transcript is the record of your acceptance).
3. Upload your file `<handle>.jsonl` in the ticket. Optional local check:
   ```
   python scoring/validate.py <handle>.jsonl
   ```
4. Maintainers validate and review it in the ticket and put it in `datasets/community-instruct-tr/submissions/`.

## Review
Maintainers spot-check a sample of every submission for originality and quality. Records that look copied or AI-generated are rejected.

Note: the AI-generated records in `synthetic-instruct-tr` are a separate, maintainer-run track. They carry `origin: ai-generated` plus `generator` and are not accepted as contributions here.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
