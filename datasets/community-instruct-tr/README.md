# community-instruct-tr (pilot)

Original Turkish instruction-response pairs written by the community.

- **Rights:** all financial rights assigned to the Project via [CONTRIBUTOR-AGREEMENT.md](../../contribution/CONTRIBUTOR-AGREEMENT.md) (v0.1 draft, lawyer review pending).
- **License on release:** decided by the Project owners (not bound by any upstream license, because there is no upstream).
- **Status:** collecting submissions. No data published yet.
- **How to contribute:** [CONTRIBUTING.md](../../contribution/CONTRIBUTING.md)

`submissions/` holds one `<handle>.jsonl` per contributor. Only validated and spot-checked files are merged into `data.jsonl`.

## Build
```
python scoring/build.py datasets/community-instruct-tr
```
Merges only files that pass validation AND whose contributor has an acceptance record. Writes `data.jsonl` (+ `data.parquet` if pyarrow is installed), `coverage.json`, `quality-report.json`, and prints what is still missing against the coverage targets in [QUALITY-GUIDE.md](../../contribution/QUALITY-GUIDE.md).

Full procedure: [MAINTAINERS.md](../../MAINTAINERS.md).

## Release checklist
- [ ] Lawyer reviewed the agreement, Rights Holder's legal name filled in
- [ ] Acceptance record for every contributor (`acceptances.csv`)
- [ ] Every submission passes `validate`
- [ ] Every submission passed the human spot-check (≥ 90%, two reviewers)
- [ ] Contamination check done against Turkish benchmark sets
- [ ] `meta.json` complete (license, rights_basis, acceptances_complete, agreement_lawyer_reviewed)
- [ ] Grade A or B, no pending manual items in `quality-report.json`
- [ ] `card` generated and read in full
- [ ] Owners chose the release license ([LICENSE-OPTIONS.md](../../LICENSE-OPTIONS.md))
- [ ] CHANGELOG updated

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
