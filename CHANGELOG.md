# Changelog

## Tooling
- 2026-12-18: scoring rubric, `score.py`, `validate.py` (schema, Turkish characters, PII with TC/IBAN/card checksums, duplicates, near-duplicates, AI-style formatting, blocklist), `review.py` (hash-bound human spot-check), `contamination.py`, `build.py` (acceptance + review gates, coverage report), `card.py`, `tdc.py`, test suite.

## Datasets
### community-instruct-tr
- No release yet. Collecting submissions.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun

## Draft 2
- synthetic-instruct-tr grew to 573 records (neptune.jsonl, neptune2-4.jsonl). Still unreviewed by a human; not a final release.
- Added coding, reasoning, rewriting and language-task categories; Turkish-specific grammar items.

Signed: xafterman · woldan · xaeonn · wno91x
