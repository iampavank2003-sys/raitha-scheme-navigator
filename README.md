# Raitha Scheme Navigator (ರೈತ ಯೋಜನೆ ಮಾರ್ಗದರ್ಶಿ)


A small open model that tells a Karnataka farmer, **in Kannada or English**, whether they qualify for a
government scheme, **why**, which documents to bring and where to apply.

It covers 8 schemes: PM-KISAN, PMFBY (crop insurance), Kisan Credit Card, Soil Health Card,
PMKSY Per Drop More Crop, PM-KUSUM (solar pumps), Krishi Bhagya (farm ponds) and Raitha Siri (millet incentive).

Built for the HackCulture × Adaption **Adaptive Intelligence Challenge** (December 2026) with Adaption's
Adaptive Data, AutoScientist and Visualize. Base model: **Qwen/Qwen3.5-4B** (Apache-2.0), LoRA adapter.

**Links:** [model on Hugging Face](https://huggingface.co/Pavank-AI-Solutions/raitha-scheme-navigator-kn) ·
[model on Kaggle](https://www.kaggle.com/models/pkaisolution/raitha-scheme-navigator-kn) ·
[evaluation notebook on Kaggle](https://www.kaggle.com/code/pkaisolution/raitha-scheme-navigator-gold-set-evaluation) ·
Kaggle datasets: [adapter](https://www.kaggle.com/datasets/pkaisolution/raitha-adapter-v1),
[frozen test set](https://www.kaggle.com/datasets/pkaisolution/raitha-gold-tes)

## Every answer has the same 7 lines

```
SCHEME (ಯೋಜನೆ): PM-KISAN
STATUS (ಅರ್ಹತೆ): NOT ELIGIBLE (ಅರ್ಹರಲ್ಲ)
REASON (ಕಾರಣ): Your family paid income tax last year. PM-KISAN excludes income-tax payers.
DOCUMENTS (ದಾಖಲೆಗಳು): Aadhaar, RTC/Pahani, bank passbook
APPLY AT (ಅರ್ಜಿ ಎಲ್ಲಿ ಸಲ್ಲಿಸಬೇಕು): pmkisan.gov.in or nearest CSC
---
NOTE (ಸೂಚನೆ): Confirm current amounts and dates at your Raitha Samparka Kendra.
```

STATUS is one of ELIGIBLE (ಅರ್ಹರು), NOT ELIGIBLE (ಅರ್ಹರಲ್ಲ), NEEDS VERIFICATION (ಪರಿಶೀಲನೆ ಅಗತ್ಯ).

## Results on a held-out test set

200 hand-checked farmer questions (25 per scheme, 104 English / 96 Kannada), never used for training,
frozen before training (SHA-256 `5554045e…7f2c8`, file `gold/gold_test.jsonl`). Same GPU, precision and greedy decoding for every row.

| | Base Qwen3.5-4B | Base + rule cards | Fine-tuned v1 | **v1 + rule cards** |
|---|---|---|---|---|
| Correct STATUS | 45.0% | 78.0% | 81.0% | **90.0%** |
| English / Kannada | 51.0 / 38.5 | 83.7 / 71.9 | 78.8 / 83.3 | **91.3 / 88.5** |
| NOT ELIGIBLE caught | 21.3% | 65.3% | 78.7% | **85.3%** |
| Wrongly told "eligible" | 8 | 8 | 17 | **8** |
| Answer in the farmer's language | 67.5% | 79.5% | 97.5% | 96.0% |
| Format followed | 92.5% | 98.5% | 100% | 100% |
| REASON correct (automatic check) | – | 76.5% | 47.0% | **71.0%** |
| **Fully usable** (STATUS right and REASON correct) | – | 58.5% | 42.0% | **65.0%** |

"Rule cards" = the official rules of the scheme, written from government sources, added to the prompt.
The "Base + rule cards" column is a control with no adapter: rule cards alone give 78%, the fine-tuned adapter adds
12 points on top (90%), mostly in Kannada (71.9 → 88.5) and in catching NOT ELIGIBLE cases (65.3 → 85.3).
The REASON check (`eval/reason_check.py`) agrees with a full hand review of 200 answers on 87% of rows.

## Reproduce the numbers

The public [Kaggle notebook](https://www.kaggle.com/code/pkaisolution/raitha-scheme-navigator-gold-set-evaluation)
is `eval/eval_kaggle.ipynb` (v1 + rule cards, the released setting): copy it, keep the two public datasets attached
(GPU T4 x2) and Run All. `eval/eval_kaggle_control.ipynb` runs the base model with the same rule cards (no adapter). The notebook checks the test file's SHA-256, writes predictions and a report,
and prints the STATUS and REASON scores.

## How to use

```bash
pip install "transformers>=5" peft accelerate torch
python infer.py --adapter Pavank-AI-Solutions/raitha-scheme-navigator-kn "ನಾನು 2 ಎಕರೆ ಜಮೀನು ಹೊಂದಿದ್ದೇನೆ, ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುತ್ತೇನೆ. ಪಿಎಂ-ಕಿಸಾನ್‌ಗೆ ಅರ್ಹನೇ?"
```

`infer.py` finds the scheme in the question, adds its rule card (`rule_cards.json`) and the system prompt
(`system_prompt.txt`), and prints the 7-line answer. Always use the rule cards: the model was evaluated with them.

## How it was built

1. **Sources** (`sources/`): official scheme pages and Karnataka guidelines, one file per scheme.
2. **Test set first** (`gold/`): 200 questions with rule-based labels, reviewed by hand and frozen.
3. **Baseline**: base Qwen3.5-4B scored 45%; it answered "needs verification" to 146 of 200 questions.
4. **Training data** (`data/`): 644 questions from 102 new rule templates (no overlap with the test set:
   max 5-gram Jaccard 0.32), every answer checked.
5. **Adaptive Data**: Adaption reworded the questions well, but its regenerated answers changed the verified
   decision in 98 of 644 rows (15%). We kept the 626 reworded questions that preserved every number and
   paired them with our verified answers: `train_v1`, 1,270 rows.
6. **AutoScientist v1**: chose 5 epochs, lr 2e-4, LoRA r32. Status accuracy 45% → 81%.
7. **Reason review**: a hand review of all 200 reasons found only 44% fully usable; the model mixed up
   facts between schemes (for example PM-KUSUM components A/B/C).
8. **Rule cards**: adding the scheme's official rules to the prompt raised STATUS to 90% and usable answers to 65%.
9. **v2, not released**: we retrained with the rule card inside every training prompt plus 256 drill rows.
   AutoScientist's judge preferred the base model's long answers (58 vs 42), so it kept a near-untrained
   setting (1 epoch, lr 1e-5). The frozen gold test decides, so the release is v1 + rule cards
   (`train/autoscientist_v2_results.md`).

## Limits

- A specialist: it always answers in the eligibility format, even for general farming questions.
- Kannada reasons are weaker than English (59% vs 82% correct).
- Rules and amounts change. Raitha Siri's latest published guidelines are for 2024-25, so the model is
  told to say NEEDS VERIFICATION. Always confirm at the Raitha Samparka Kendra.
- Not legal or financial advice; it does not apply on anyone's behalf.

## Repository

| Folder | What |
|---|---|
| `sources/` | Rules captured from official sources |
| `gold/` | The 200 frozen test questions (`gold_test.jsonl`, **evaluation only: never train on them**) and their generator |
| `data/` | Training-data generators, leakage gate, Adaptive Data analysis |
| `eval/` | Scorer, rule cards, reason checker, Kaggle notebook, reports |
| `train/` | AutoScientist configs and results |
| `screenshots/` | Adaption screens: Adaptive Data scores, AutoScientist settings, Visualize charts |
| `ADAPTION.md` | How each Adaption tool was used and what it changed |
| `infer.py` | Run the model |

License: Apache-2.0 (same as the base model).
