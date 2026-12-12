# Gold test set (held-out): DO NOT TRAIN ON THIS

- `make_gold.py`: generator (seed 20261208, reproducible). Every label comes from a rule written in `../sources/*.md`.
- `gold_test.jsonl`: 200 cases. Fields: `id, scheme_id, scheme, lang, question, status, reason, documents, apply_at, note, gold_answer, template_id, rule_source`.
- `gold_review.csv`: human review sheet (opens in Excel / Google Sheets with Kannada intact). The 40 rows marked `REVIEW_THIS = YES` are at the top.

## Composition
- 200 cases, 25 per scheme × 8 schemes; 104 English / 96 Kannada.
- STATUS: ELIGIBLE 73 (36%), NOT ELIGIBLE 75 (38%), NEEDS VERIFICATION 52 (26%).
- Raitha Siri has no ELIGIBLE cases on purpose: the latest official guidelines are 2024-25, so even a farmer who meets every rule gets NEEDS VERIFICATION.

## Rules
1. Never upload these files to Adaption, and never put them in a training set or an AutoScientist run.
2. When generating training data, use different templates and wording (and check for overlap before training).
3. Scoring (Step 1.4): primary metric = STATUS accuracy; secondary = format compliance (all 6 fields present) and REASON correctness (LLM judge against `reason`).
4. After human review, freeze the set: record the SHA-256 of `gold_test.jsonl` in `FROZEN.txt` and do not edit it after that.
