# Baseline: Qwen/Qwen3.5-4B (no fine-tuning)

- Run: Kaggle, GPU T4 x2, bfloat16, greedy decoding, max_new_tokens 450, thinking disabled, same system prompt as `eval/system_prompt.txt`
- Test set: `gold/gold_test.jsonl` (200 cases, SHA-256 5554045e…f2c8), run on 2026-12-08/09
- Raw files (download from Kaggle Output into this folder): `baseline_predictions.jsonl`, `baseline_report.json`

| Metric | Baseline |
|---|---|
| STATUS accuracy (strict) | **45.0%** |
| STATUS accuracy (lenient) | 45.0% |
| Format compliance (all 6 fields) | 92.5% |
| Answer language matches question | 67.5% |
| No status found | 0.5% |
| English questions | 51.0% |
| Kannada questions | 38.5% |

Accuracy by gold status: ELIGIBLE 37.0% · NOT ELIGIBLE **21.3%** · NEEDS VERIFICATION 90.4%

Accuracy by scheme: SHC 80 · PM-KISAN 68 · Raitha Siri 60 · KCC 40 · PM-KUSUM 40 · PMFBY 28 · Krishi Bhagya 24 · PMKSY-PDMC 20

Confusion (rows = gold, cols = predicted):

| gold \ pred | ELIGIBLE | NOT ELIGIBLE | NEEDS VERIFICATION | none |
|---|---|---|---|---|
| ELIGIBLE (73) | 27 | 0 | 46 | 0 |
| NOT ELIGIBLE (75) | 5 | 16 | 53 | 1 |
| NEEDS VERIFICATION (52) | 3 | 2 | 47 | 0 |

## What it means
1. **The base model hedges.** It answered NEEDS VERIFICATION 146 times out of 200, even though only 52 cases need it. Its 90% score on NEEDS VERIFICATION comes from always saying it, not from understanding.
2. **It rarely says NOT ELIGIBLE (21%).** It doesn't know the written exclusions (income-tax payer, earlier farm pond, 5 km sub-station rule, 7-year drip rule, ragi not covered...).
3. **Kannada is weaker:** 38.5% accuracy vs 51% in English, and about 1 in 3 answers is in the wrong language.
4. **Format is already mostly followed (92.5%)** when given the system prompt, so the gain must come from knowledge and decisiveness.

## Targets for fine-tuning
- STATUS accuracy ≥ 75% overall, ≥ 70% on Kannada
- NOT ELIGIBLE recall ≥ 70%, and NEEDS VERIFICATION used only when information is really missing
- Format ≥ 98%, language match ≥ 95%
