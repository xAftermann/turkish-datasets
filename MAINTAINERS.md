# Maintainer Guide

All commands run from `turkish-datasets/` through `python tdc.py <command>`. Run `python tdc.py test` after any change to the tools.

## One-time setup (before the first real submission)
- [ ] Replace "xafterman" in `contribution/CONTRIBUTOR-AGREEMENT.md` with the Rights Holder's full legal name.
- [ ] Lawyer reviews the agreement (Turkish copyright law, FSEK). Bump the version if the text changes (`v0.2`) and update the `AGREEMENT` constant in `scoring/validate.py`.
- [ ] Set up the Discord ticket panel from `contribution/DISCORD-TEMPLATES.md` with ticket transcripts enabled.
- [ ] Fill `scoring/blocklist.txt`.
- [ ] Copy `meta.example.json` to `datasets/community-instruct-tr/meta.json`.

## Per submission (inside the ticket)
1. Contributor accepts the agreement in the ticket form. Add a row to `contribution/acceptances.csv` (private file).
2. Save the uploaded file as `datasets/community-instruct-tr/submissions/<handle>.jsonl`.
3. `python tdc.py validate datasets/community-instruct-tr/submissions/<handle>.jsonl`
   Errors go back to the contributor. Read every warning yourself.
4. `python tdc.py review-sample datasets/community-instruct-tr/submissions/<handle>.jsonl`
   Two maintainers (not the contributor) fill `reviews/<handle>.csv` (y/n per column). Check originality by searching distinctive phrases on the web and reading the text out loud.
5. `python tdc.py review-score datasets/community-instruct-tr/reviews/<handle>.csv --meta datasets/community-instruct-tr/meta.json`
   Pass needs ≥ 90% of sampled records fully ok. A fail rejects the whole file. The contributor may resubmit a revised file (new sample is drawn).
6. If the file is edited after review the review is void (checked by hash). Review again.

## Release
1. `python tdc.py contamination datasets/community-instruct-tr/data.jsonl <benchmark files> --meta datasets/community-instruct-tr/meta.json`
   Benchmarks to check: any Turkish eval sets you plan to compare models on. Remove flagged records and rebuild.
2. `python tdc.py build datasets/community-instruct-tr`
3. Set in `meta.json`: `license` (see `LICENSE-OPTIONS.md`), `rights_basis: "contributor-assignment"`, `acceptances_complete: true` (every contributor has a row), `agreement_lawyer_reviewed: true`, `documentation_score` (0-5 after reading the card).
4. `python tdc.py build datasets/community-instruct-tr` again so the score picks up meta.json, then `python tdc.py card datasets/community-instruct-tr`.
5. Read the generated card fully. Fix `meta.json` (`summary_tr`, `source_note`) rather than editing the card by hand.
6. Release only when: grade is A or B, no pending manual items, coverage gaps are written in the card, tests pass.
7. Tag the version in `CHANGELOG.md`. Keep `data.jsonl` + `quality-report.json` of every released version.

## Roles
- **Rights Holder:** owns the data, signs off on license and release.
- **Reviewers:** at least two people, never reviewing their own submissions.
- **Ticket staff:** collect acceptances and files, keep `acceptances.csv` private.

## Never
- Add records written by an AI tool, or edit contributor text with one. Origin is the legal basis of this dataset.
- Publish `acceptances.csv`, review CSVs with contributor IDs, or Discord IDs.
- Use `--allow-unreviewed` outside tests.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun

## Spot-check for model-generated data
`python tdc.py review-set datasets/<name> --n 100` draws one mixed sample over all submission files into `reviews/set.csv` (columns correct, turkish_ok, no_pii; no 'original' column because a human cannot check authorship of model output). A person fills y/n, then `python tdc.py review-score datasets/<name>/reviews/set.csv --meta datasets/<name>/meta.json`. The result covers every file by hash; editing any file afterwards invalidates it. The reviewer must be a person, not the model that wrote the data.

Signed: xafterman · woldan · xaeonn · wno91x
