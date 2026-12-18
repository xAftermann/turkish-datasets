# synthetic-instruct-tr

Synthetic Turkish instruction-response pairs (SFT / QA).

- Every record carries `origin` and `generator` fields.
- Same pipeline as the other datasets: `python tdc.py validate`, `review-sample`, `review-score`, `contamination`, `build`, `card`. See [MAINTAINERS.md](../../MAINTAINERS.md).
- Release needs: hand-check of a random sample, contamination check, `meta.json` with `rights_basis: "ai-generated"`, `ai_terms_reviewed` and `agreement_lawyer_reviewed` both true.

## Special categories
- `safety`: refusals of harmful requests (with a safe alternative), cautious answers on health/law/finance, and honest "I don't know / no live data" answers.
- `dialogue`: multi-turn. The earlier turns are stored in `input` as `Önceki konuşma:` followed by `Kullanıcı:` / `Asistan:` lines; `instruction` is the last user message and `response` the assistant reply.
- Some `open_qa`, `general_qa`, `reasoning` and `brainstorming` records are deliberately long (3-5 paragraphs) so the set is not only short answers.

---

Prepared by xafterman · woldan · xaeonn · wno91x
Community: https://discord.gg/6dAdB9UCun
