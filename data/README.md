# data/ — training seed (Phase 2, step 2.1)

| File | What it is |
|---|---|
| `make_train_seed.py` | Generates the seed from 102 rule templates grounded in `../sources/*.md` (seed 20261209) |
| `train_seed.jsonl` | 644 rows: `id, scheme_id, lang, status, prompt, completion, reason, template_id, rule_source` |
| `train_seed.csv` | Same rows as `prompt, completion` + metadata, for upload to Adaption |
| `check_overlap.py` | Leakage + quality gate against the frozen gold test set |
| `overlap_report.txt` | Latest result of the gate |
| `train_review.csv` | 30 rows for a human spot-check (open in Excel) — reviewed by the author, all OK |
| `blueprint.txt` | Blueprint pasted into Adaption: keep the 7-line format, never change STATUS, no invented numbers |
| `check_adapted.py` | Generic gate for an adapted file (one prompt + one completion column) |
| `adapted/raitha_scheme_navigator_seed.jsonl` | Adaption Adaptive Data output (run 1): original + enhanced prompt/completion + persona |
| `build_train_v1.py` | Builds `train_v1` = seed + Adaption-rephrased questions paired with the **verified** answers |
| `train_v1.jsonl` / `train_v1.csv` | **1,270 rows — the AutoScientist training set (v1)** |
| `adapted/status_flips.csv` | The 98 rows where Adaption's regenerated answer changed the verified STATUS (evidence) |
| `adapted/build_v1_report.txt`, `overlap_report_train_v1.txt` | Build summary and leakage gate for v1 (PASS) |

## Composition
- 644 rows, 8 schemes; ELIGIBLE 37% / NOT ELIGIBLE 39% / NEEDS VERIFICATION 24%
- Kannada 58% / English 42%
- Built to fix what the baseline got wrong: decisive NOT ELIGIBLE answers with the exact rule
  as the reason, more Kannada, NEEDS VERIFICATION only when a fact is genuinely missing.

## Separation from the test set (no leakage)
- All scenario templates are new; farmer names, districts, intros and question endings are
  disjoint from `../gold/make_gold.py`. Only the per-scheme constants (official name, documents,
  where to apply, note) are shared, because they are facts.
- `check_overlap.py`: 0 exact duplicates; max char-5-gram Jaccard to any gold question 0.316
  (fail threshold 0.80); longest shared word run 6 (rule phrases like "recorded in the crop survey").
- Our scorer on the training answers: format 644/644, STATUS 644/644, language 644/644.

## Adaptive Data run 1 (2026-12-09, 7 credits)
Settings: Instruction dataset, no expansion, Prompt Rephrase + Deduplication (+ persona/metadata injection,
which the app ties to Rephrase), Blueprint = `blueprint.txt` rules, Reasoning / Hallucination mitigation /
House Special off. Adaption quality score: **B 8.0 → C 6.7** (prompts grew from 36 to 99 words).

What we found in all 644 rows:
- Rephrased **questions** kept the farmer's facts: same language 644/644, every number kept 626/644.
- Regenerated **answers** changed the verified STATUS in **98 rows (15.2%)**, e.g. a 200 kW solar plant
  marked ELIGIBLE although PM-KUSUM Component A needs ≥ 500 kW; land 18 km from a sub-station marked
  "needs verification" although the rule is ≤ 5 km. They also rewrote documents / apply-at lines.

Decision: never train on Adaption's regenerated answers. Use each rephrased question that keeps every
number and the language, paired with the hand-verified answer → `train_v1` (644 seed + 626 rephrased = 1,270).
This is also the core motivation for the project: even a large general model gets scheme rules wrong.

## train_v1 pass + AutoScientist v1 (2026-12-09/10)
- Uploaded `train_v1.csv` to Adaption, dedup-only pass (13 credits): quality **8.0 -> 8.4 (+5.0%)**, grade B.
- AutoScientist v1 launched 2026-12-10, **0 credits** (free-month voucher):
  Instruction Tuning, Tiny AutoScientist, columns **Original prompt / Original completion**,
  both augmentation sliders 0 (no extra rows), model **Qwen/Qwen3.5-4B** (same as baseline; site default was Gemma 3 4B).
  Starting recipe: LoRA r=32, alpha=64, all linear layers, 3 epochs, lr 5e-5 cosine, warmup 0.06,
  SFT with train_on_inputs=false. AutoScientist searches around this recipe.
- Screenshots: `screenshots/04`-`07` on the Desktop copy.

## Next
When the run finishes: download the adapter, run `eval/eval_kaggle.ipynb` on the gold set with the same settings
as the baseline (set ADAPTER_DIR and RUN_NAME), compare with baseline 45.0%.
Never upload anything from `../gold/`.
