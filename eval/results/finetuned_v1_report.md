# Fine-tuned v1 vs baseline on the frozen gold set (2026-12-11)

- Model: Qwen/Qwen3.5-4B + AutoScientist LoRA `adaption_qwen3_5_4b_raitha_scheme_navigator_a3fd3e88`
- Run: Kaggle private notebook `pkaisolution/notebook62aa25accc`, Version 1, GPU T4 x2, 3,228 s
- Same as baseline: 200 gold cases (SHA-256 checked in the run), system prompt, scorer, bfloat16, greedy, max_new_tokens 450, thinking off
- Different from baseline: base model loaded as `Qwen3_5ForConditionalGeneration` so the adapter's weight names match; pip packages were the latest on each run day
- Adapter check: 128 of 128 LoRA B matrices non-zero
- Raw files (download from the notebook's Output tab into this folder): `finetuned_v1_predictions.jsonl`, `finetuned_v1_report.json`

| Metric | Baseline | Fine-tuned v1 | Target | Met |
|---|---|---|---|---|
| STATUS accuracy | 45.0% (90/200) | **81.0% (162/200)** | 75% | yes |
| English | 51.0% | 78.8% | - | - |
| Kannada | 38.5% | **83.3%** | 70% | yes |
| ELIGIBLE recall | 37.0% | 90.4% | - | - |
| NOT ELIGIBLE recall | 21.3% | **78.7%** | 70% | yes |
| NEEDS VERIFICATION recall | 90.4% | 71.2% | - | went down |
| Format | 92.5% | 100% | 98% | yes |
| Answer language matches | 67.5% | 97.5% | 95% | yes |

| Scheme | Baseline | Fine-tuned v1 |
|---|---|---|
| PM-KISAN | 68 | 92 |
| PMFBY | 28 | 92 |
| Krishi Bhagya | 24 | 88 |
| PM-KUSUM | 40 | 88 |
| Soil Health Card | 80 | 88 |
| PMKSY-PDMC | 20 | 76 |
| KCC | 40 | 68 |
| Raitha Siri | 60 | **56** (went down) |

Confusion (rows = gold, cols = predicted):

| gold \ pred | ELIGIBLE | NOT ELIGIBLE | NEEDS VERIFICATION |
|---|---|---|---|
| ELIGIBLE (73) | 66 | 4 | 3 |
| NOT ELIGIBLE (75) | 6 | 59 | 10 |
| NEEDS VERIFICATION (52) | 11 | 4 | 37 |

## Known weaknesses (state these in the model card)
1. **False "ELIGIBLE": 17 of 200** (6 should be NOT ELIGIBLE, 11 NEEDS VERIFICATION). The baseline made 8. This is the most harmful error for a farmer.
2. **The score checks STATUS, format and language, not whether REASON is correct.** Of the 4 sample answers printed in the log, all 4 had the right status but 2 had a bad reason:
   - gold-142 (PM-KUSUM): tells a grid-connected farmer to use Component A. The source says Component C.
   - gold-004 (PM-KISAN): garbled Kannada reason that switches into English mid-sentence.
   Four samples are too few to estimate a rate. Reasons need a proper review.
3. Raitha Siri and KCC are the weakest schemes.
4. One test set of 200 synthetic cases written by the project, not real farmer queries.

## Rule for any v2
Do not write training rows from individual gold mistakes. That would leak the test set and make the score meaningless.
