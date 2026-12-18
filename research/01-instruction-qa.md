# Research 01 — Turkish Instruction / QA (SFT) candidates

> **UPDATE:** Owner requirement = rights fully ours, no legal risk. Every third-party dataset below carries upstream terms (ShareAlike, NC, ToS), so none qualifies. The pilot is instead **`community-instruct-tr`**: original text written by contributors who assign their rights to the Project. The table below stays as a record of what was checked and why it was not used.

Date: 2026-12-18. Licenses read from Hugging Face dataset metadata (API). "Upstream" = license/terms of the data the dataset was derived from.

| Candidate | Size | Card license | Upstream | Decision |
|---|---|---|---|---|
| `atasoglu/databricks-dolly-15k-tr` | ~15k, 14 MB | CC-BY-SA-3.0 | Dolly-15k: human-written by Databricks employees, CC-BY-SA-3.0 | **SELECTED (pilot)** |
| `turkish-nlp-suite/InstrucTurca` | 1M–10M | CC-BY-SA-4.0 | Built from English sets incl. OpenOrca / Open-Platypus (GPT-generated parts) | Hold: check upstream terms first |
| `TFLai/Turkish-Alpaca` | 10k–100k | Apache-2.0 (card) | Alpaca = CC-BY-NC-4.0, generated with OpenAI model output | **Rejected**: card license conflicts with upstream |
| `malhajar/alpaca-gpt4-tr` | 10k–100k | none | Alpaca-GPT4 (GPT-4 output) | **Rejected**: no license |
| `cenfis/alpaca-turkish-combined` | – | none | Mixed (Alpaca + Dolly-tr parts) | **Rejected**: no license |
| `SoAp9035/turkish_instructions` | 10k–100k | Apache-2.0 | Derived from `afkfatih/turkishdataset`, provenance unclear | Hold: provenance unknown |
| `atasoglu/instruction-turkish` | <1k | Apache-2.0 | Unclear, too small | Skip |
| `boun-tabi/squad_tr` | 100k–1M | CC-BY-NC-ND-4.0 | SQuAD (CC-BY-SA-4.0) | **Rejected**: NC + ND |
| `ogulcanaydogan/Turkish-LLM-v10-Training` | 100k–1M | Apache-2.0 | Not verified | Hold: verify provenance |
| TQuAD (Teknofest 2018) | small | not found | – | Hold: license not found |

## Pilot choice: `atasoglu/databricks-dolly-15k-tr`
- Clean provenance: human-written source, no model-generated outputs.
- Revision pinned: `7d87d7bb78e6e8227342081501ad42972d14c588` (2023-05-01).
- File: `databricks-dolly-15k-tr.jsonl`, 14,020,353 bytes.
- Task categories in Dolly: open_qa, closed_qa, general_qa, classification, information_extraction, summarization, brainstorming, creative_writing.

### Obligations
- **ShareAlike:** our processed version must also be CC-BY-SA-3.0 (keep the same license, do not relicense).
- **Attribution:** credit Databricks (Dolly 15k) + atasoglu (translation) in the card.
- The README/signature credit stays in README and card, not in data files.

### Known risks (to measure with score.py and note in the card)
- Machine-translated with `googletrans` (unofficial Google Translate client): expect translation artifacts, broken code/number/names, untranslated fragments.
- Some Dolly records contain Wikipedia context text (CC-BY-SA, compatible).
- Possible PII from Wikipedia context (public figures) — run PII filter.
- Benchmark overlap check still needed.

## Next steps
1. Download the pinned file into `datasets/dolly-15k-tr/raw/` (untrusted, kept apart from scripts).
2. Run `score.py` for a baseline score.
3. Clean (NFC, mojibake, dedup, PII), re-score, write card.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
