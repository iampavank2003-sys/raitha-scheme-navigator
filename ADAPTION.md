# How this project used Adaption: Adaptive Data, AutoScientist and Visualize

Screenshots referenced below are in `screenshots/`. Total spend: **56 credits** of 1,250
(pilot 20, seed adaptation 7, train_v1 pass 13, train_v2 pass 16). Both AutoScientist runs were free
under the free-month AutoScientist voucher.

## 1. Adaptive Data

| Run | Data | Recipes | Result | What we learned |
|---|---|---|---|---|
| Pilot (Dec 8) | 100 invented rows, + Kannada copies | Invent + translate | 200 rows, ~20 credits | Kannada output is fluent, but invented answers had factual errors (e.g. "passenger letter" for Pahani) and schemes outside our list. Decision: write the rules ourselves from official sources. |
| Seed (Dec 9) | `train_seed.csv`, 644 hand-built rows | Prompt Rephrase + Deduplication, Blueprint (keep 7-line format, never change STATUS) | Quality B 8.0 → C 6.7, 7 credits (screens 01, 02) | Rephrased **questions** were good: 626/644 kept every number and the language. Regenerated **answers** changed the verified eligibility decision in **98 rows (15.2%)**. Example: a 200 kW solar plant marked eligible although PM-KUSUM needs at least 500 kW. |
| train_v1 (Dec 9) | 644 seed + 626 rephrased questions, all paired with verified answers = 1,270 rows | Deduplication only | Quality 8.0 → 8.4, 13 credits (screens 03, 04) | The rephrased questions became our diversity; answers stayed ours. |
| train_v2 (Dec 12) | 1,270 + 256 drill rows; every prompt = official rule card + question | Deduplication only ("House Special" switched off) | Quality C 6.0 → **A 9.2**, all 1,526 rows kept, 16 credits (screens 08-10) | The long rule-card prefix did not trigger false duplicates. |

Rule we followed after the seed run: **Adaption may reword questions; only hand-verified answers are trained on.**
Evidence: `data/adapted/status_flips.csv`.

## 2. AutoScientist

| Run | Dataset | Settings | Outcome |
|---|---|---|---|
| v1 (Dec 10) | train_v1, 1,270 rows | Instruction Tuning, Tiny (<10B), **Qwen3.5-4B**, columns Original prompt / Original completion, 0 augmentation rows. Start recipe LoRA r32/α64, 3 epochs, lr 5e-5 | AutoScientist moved to **5 epochs, lr 2e-4**. Judge win rate 61.5% on our task. Our gold test: **45% → 81%** STATUS accuracy (screens 05-07). |
| v2 (Dec 12) | train_v2, 1,526 rows | Same, starting from v1's winning recipe (5 epochs, r32/α64) so that only the data changes | AutoScientist kept the **lightest** candidate: 1 epoch, lr 1e-5, LoRA r8/α16; loss only 1.95 → 1.70. Judge: **base 58, adapted 42**; agriculture domain eval base 40, adapted 70 (screen 16). Not released: see below. |

Why v2 lost: with the rule card in the prompt, the base model already writes long card-based answers, and the
judge preferred those to our strict 7-line format. AutoScientist optimises judge win rate, so the strongly trained
candidates lost and the one closest to the base model won. Our task metric is the frozen gold test, so we released
**v1 + rule cards at answer time** (90% STATUS). Lesson: check that the search objective matches the task metric.

Notes:
- The site defaults to Gemma 3 4B and to Adaption's own regenerated answer column ("Enhanced completion");
  we switched to Qwen3.5-4B (same model as the baseline) and to the verified "Original completion" both times.
- We set both augmentation sliders to 0: extra generated rows would not be checked against official rules.
- AutoScientist's general-agriculture domain eval went 98-0 for the base model. Expected: our model always answers
  in the 7-line eligibility format, so it is a specialist. Reported in the model card.

## 3. Visualize

| Dataset | Question / chart | What it showed and what we did |
|---|---|---|
| seed | "Most-mentioned application channel for each scheme" (screen 15) | KCC → bank 100%, PDMC → government office 100%; Raitha Siri lowest at 69.7%. Confirmed every scheme's APPLY AT line is consistent; Raitha Siri needs a crop survey, not a form, so lower agreement is expected. |
| train_v1 | "Farmer cases by eligibility decision" (screen 14) | ELIGIBLE 37.1% / NOT ELIGIBLE 39.2% / NEEDS VERIFICATION 23.7%. Balanced labels, so the model is not pushed back toward "needs verification" (the baseline's main failure: 146 of 200). |
| train_v2 | Auto-generated charts (screens 11-13): eligibility by scheme, leading barrier per scheme, document requirements, channels, outcome by detail mentioned | Raitha Siri has **no ELIGIBLE rows** (by design: only 2024-25 guidelines are published). Leading barriers match the rule cards (Soil Health Card: site not cultivated farmland 55%; KCC: age outside 18-75; Krishi Bhagya: pond already received). |

## 4. What we did outside Adaption (and why)

- **Held-out test**: 200 questions built from a separate generator, reviewed by hand and frozen (SHA-256) before any
  training; never uploaded to Adaption.
- **Evaluation**: Kaggle T4 x2 notebook (`eval/eval_kaggle.ipynb`), same settings for every model.
- **Reason quality**: hand review of all 200 v1 reasons, then an automatic checker (`eval/reason_check.py`, 87% agreement).
- **Rule cards**: the official rules per scheme (`eval/rule_cards.json`), given to the model at answer time.
  This alone raised v1 from 81% to 90% and fully usable answers from 42% to 65%.
