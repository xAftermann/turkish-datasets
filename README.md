# Turkish Datasets

Community-driven Turkish datasets for AI training.

Each dataset is quality-scored (see [`scoring/RUBRIC.md`](scoring/RUBRIC.md)) and documented with recommended AI training use cases (auto-generated dataset card).

## Datasets

| # | Dataset | Task | Size | License | Score | Status |
|---|---|---|---|---|---|---|
| 1 | [synthetic-instruct-tr](datasets/synthetic-instruct-tr/README.md) | SFT (instruction following) | 868 records | CC BY 4.0 (not yet lawyer-reviewed) | see dataset card (auto-generated) | draft, unreviewed |
| 2 | [preference-tr](datasets/preference-tr/README.md) | Preference (DPO / reward) | 35,754 pairs (280 written, 2,137 real small-model errors, rest rule-based; 7,087-pair balanced mix) | CC BY 4.0 (not yet lawyer-reviewed) | no score yet | draft, model-generated, unreviewed |
| 3 | [community-instruct-tr](datasets/community-instruct-tr/README.md) | SFT | 0 | CC BY 4.0 with rights assignment | n/a | collecting submissions via Discord ticket |
| 4 | Turkish sentiment | Classification | n/a | n/a | n/a | planned |
| 5 | Turkish NER | NER | n/a | n/a | n/a | planned |
| 6 | TR-EN parallel | Translation | n/a | n/a | n/a | planned |
| 7 | Clean Turkish web text | Pretraining | n/a | n/a | n/a | planned |
| 8 | Turkish speech | ASR | n/a | n/a | n/a | planned |

Licenses: data under CC BY 4.0 with one condition, credit our Discord ([DATA-LICENSE.md](DATA-LICENSE.md)). Tools under MIT ([LICENSE](LICENSE)).
The score is computed by `tdc.py card` and lives only in each dataset card. It stays low until lawyer review, a human spot-check and the contamination check are done.

## Docs
| File | For |
|---|---|
| [contribution/CONTRIBUTING.md](contribution/CONTRIBUTING.md) | Contributors: format, rules, how to submit (Discord ticket) |
| [contribution/QUALITY-GUIDE.md](contribution/QUALITY-GUIDE.md) | Contributors: what a good record is, coverage targets |
| [contribution/CONTRIBUTOR-AGREEMENT.md](contribution/CONTRIBUTOR-AGREEMENT.md) | Rights assignment (draft, lawyer review pending) |
| [MAINTAINERS.md](MAINTAINERS.md) | Maintainers: setup, per-submission steps, release checklist |
| [POLICIES.md](POLICIES.md) | Privacy, safety, originality, takedown, versioning |
| [LICENSE-OPTIONS.md](LICENSE-OPTIONS.md) | Owner: release license choices |
| [research/](research) | Source and license research |
| [CHANGELOG.md](CHANGELOG.md) | Releases |

## Tools
All through `python tdc.py <command>`:

| Command | What it does |
|---|---|
| `validate` | Schema, Turkish characters, personal data (TC/IBAN/card checksums), duplicates, AI-style formatting, blocklist |
| `review-sample` / `review-score` | Random human spot-check, bound to the file hash; pass threshold 90% |
| `contamination` | Overlap check against benchmark files |
| `build` | Merges only validated + accepted + reviewed submissions; coverage report; quality score |
| `card` | Generates DATASET-CARD.md from the measured numbers |
| `score` | Scores any JSONL by the rubric |
| `compare` | Measures several datasets the same way (Turkish rate, special characters, duplicates, diversity) |
| `test` | Runs the test suite (22 tests) |

## Layout
```
template/      dataset card template (the generator follows it)
scoring/       rubric + all tools
contribution/  agreement, guides, ticket templates, private acceptances.csv
research/      source/license research notes
tests/          test suite
datasets/       one folder per dataset
```

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
