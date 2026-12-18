# synthetic-instruct-tr

Synthetic Turkish instruction-response pairs (SFT / QA).

- Every record carries `origin` and `generator` fields.
- Same pipeline as the other datasets: `python tdc.py validate`, `review-sample`, `review-score`, `contamination`, `build`, `card`. See [MAINTAINERS.md](../../MAINTAINERS.md).
- Release needs: hand-check of a random sample, contamination check, `meta.json` with `rights_basis: "ai-generated"`, `ai_terms_reviewed` and `agreement_lawyer_reviewed` both true.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
