# Policies

## Privacy and personal data
- No personal data of private persons in any record: names, phone numbers, emails, ID numbers (TC kimlik), IBAN/card numbers, home addresses, social handles.
- The validator blocks emails, phones, valid TC kimlik numbers, IBANs and valid card numbers. It warns on social handles and street addresses. Humans must check the rest. Public figures' publicly known facts are fine, private details are not.
- Contributor identity data (Discord ID, ticket id) stays in the private `acceptances.csv`. Anonymous contributors appear as `anonymous` in the data.

## Content safety
- No hate speech, sexual content involving minors, instructions for serious harm, or targeted harassment. Maintainers reject such records, and may reject the whole file.
- Sensitive topics (health, law, finance) must be general information, no personalized advice.
- `scoring/blocklist.txt` holds terms that cause automatic rejection.

## Originality
- Every record must be written by the contributor. No copying, no AI-generated text, no machine translation.
- The check is: contributor attestation + validator heuristics + human spot-check of a random sample. This lowers risk, it does not prove origin. The dataset card says so.
- A file with a failed spot-check is rejected entirely.

## Model-generated data (`synthetic-instruct-tr` only)
- The no-AI rule above is for `community-instruct-tr`. `synthetic-instruct-tr` is model-generated on purpose.
- Every such record has `origin: ai-generated` and a `generator` (model name), and never claims `original_work`. We do not present it as human-written.
- Its spot-check is one dataset-wide sample (`tdc.py review-set`) done by a person, without the "original" column.
- Open points, not verified by lawyers: copyright status of model output, and the generator's terms of use about training other models with its output. The data licence (CC BY 4.0) is a maintainer decision, see `DATA-LICENSE.md`.

## Takedown and corrections
- A contributor can ask for removal of their records at any time through a ticket. The Rights Holder removes them from the next release, and publishes a new version. Copies already released cannot be recalled, and the contributor is told that.
- Anyone who finds personal data, copied text, or harmful content in a release can open a ticket. Maintainers answer within 7 days and fix in the next version.

## Versioning
- Semantic versions: MAJOR = schema change, MINOR = new records or categories, PATCH = removals/fixes.
- Every release records: version, date, record count, quality score, contributors count in `CHANGELOG.md`.

## Attribution
- Contributors are credited by handle in the card unless they chose anonymous.
- The signature (`Prepared by xafterman · woldan · xaeonn · wno91x`, Discord link) goes in READMEs and dataset cards only, never inside data files.
