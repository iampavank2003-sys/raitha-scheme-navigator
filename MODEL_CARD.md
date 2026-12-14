---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
library_name: peft
pipeline_tag: text-generation
language:
  - kn
  - en
tags:
  - lora
  - agriculture
  - government-schemes
  - karnataka
  - kannada
  - eligibility
  - adaption
  - autoscientist
model-index:
  - name: raitha-scheme-navigator-kn
    results:
      - task:
          type: text-generation
          name: Scheme eligibility (STATUS accuracy)
        dataset:
          type: custom
          name: Raitha gold test set (200 held-out questions, en + kn)
        metrics:
          - type: accuracy
            name: STATUS accuracy (v1 + rule cards)
            value: 90.0
---

# Raitha Scheme Navigator (ರೈತ ಯೋಜನೆ ಮಾರ್ಗದರ್ಶಿ)

A LoRA adapter for **Qwen/Qwen3.5-4B** that answers a Karnataka farmer's question, **in Kannada or English**:
*am I eligible for this scheme, why, what documents do I need, and where do I apply?*

Schemes: PM-KISAN · PMFBY (crop insurance) · Kisan Credit Card · Soil Health Card · PMKSY Per Drop More Crop ·
PM-KUSUM (solar pumps) · Krishi Bhagya (farm ponds) · Raitha Siri (millet incentive).

Trained with Adaption's AutoScientist for the HackCulture × Adaption Adaptive Intelligence Challenge (Dec 2026).

## Why

Farmers miss benefits they qualify for, or pay agents to find out. The base model answers "needs verification"
to almost everything (146 of 200 test questions) and gets only 45% of decisions right. This model gives a
decision, the exact rule behind it, and the next step, in the farmer's language.

## Output format (always 7 lines)

```
SCHEME (ಯೋಜನೆ): PM-KUSUM (solar pumps) (ಪಿಎಂ-ಕುಸುಮ್ (ಸೋಲಾರ್ ಪಂಪ್))
STATUS (ಅರ್ಹತೆ): NOT ELIGIBLE (ಅರ್ಹರಲ್ಲ)
REASON (ಕಾರಣ): Component B is for off-grid pumps in areas without electricity; with a grid connection your land qualifies only for Component C.
DOCUMENTS (ದಾಖಲೆಗಳು): To confirm with the state agency; usually Aadhaar, RTC/Pahani, bank passbook, photo, and for Component C the pump's electricity connection (RR number)
APPLY AT (ಅರ್ಜಿ ಎಲ್ಲಿ ಸಲ್ಲಿಸಬೇಕು): Karnataka's state implementing agency only (see 'State Portals' on pmkusum.mnre.gov.in); helpline 1800-180-3333
---
NOTE (ಸೂಚನೆ): Never pay registration fees on unofficial PM-KUSUM websites; apply only through the state agency. Confirm current amounts and dates at your Raitha Samparka Kendra.
```

(A real output on a held-out test question.)

## How to use

Give the model the scheme's **rule card** (official rules) in the system prompt, as in the evaluation.
`infer.py`, `rule_cards.json`, `rule_cards.py` and `system_prompt.txt` in this repository do this for you:

```bash
pip install "transformers>=5" peft accelerate torch
python infer.py --adapter Pavank-AI-Solutions/raitha-scheme-navigator-kn "I am 29, my pump is on the grid. Can I get an off-grid solar pump under PM-KUSUM?"
```

Needs a GPU with about 10 GB in bf16. Greedy decoding, `enable_thinking=False`.

## Evaluation

**Test set:** 200 questions written from a separate generator (25 per scheme; 104 English, 96 Kannada;
ELIGIBLE 73 / NOT ELIGIBLE 75 / NEEDS VERIFICATION 52), labelled from official rules, reviewed by hand and
frozen (SHA-256 `5554045e2da48b8017f5e4c26bb7caa5454e47d4b2f30df0c76288a7d0b7f2c8`) before training.
No training row is closer than 0.37 character-5-gram Jaccard to any test question.
Same hardware (Kaggle T4 x2), bf16 and greedy decoding for every model.

| Metric | Base Qwen3.5-4B | Base + rule cards (control) | v1 | **v1 + rule cards (this release)** |
|---|---|---|---|---|
| STATUS accuracy | 45.0 | 78.0 | 81.0 | **90.0** |
| English / Kannada | 51.0 / 38.5 | 83.7 / 71.9 | 78.8 / 83.3 | 91.3 / 88.5 |
| NOT ELIGIBLE recall | 21.3 | 65.3 | 78.7 | 85.3 |
| NEEDS VERIFICATION recall | 90.4 | 76.9 | 71.2 | 84.6 |
| Told "eligible" wrongly | 8 | 8 | 17 | 8 |
| Format followed | 92.5 | 98.5 | 100 | 100 |
| Answered in the question's language | 67.5 | 79.5 | 97.5 | 96.0 |
| REASON correct (automatic checker) | – | 76.5 | 47.0 | 71.0 |
| Fully usable (STATUS + REASON right) | – | 58.5 | 42.0 | 65.0 |

The REASON checker compares each reason with the gold reason and flags known wrong claims per scheme; it agrees
with a full hand review of 200 v1 answers on 87% of rows. Hand review of v1: 44% fully usable.

**What the adapter adds.** The control column is the base model given the same rule cards, no adapter
(`eval/eval_kaggle_control.ipynb`). Rule cards alone take the base model from 45% to 78%; the fine-tuned adapter
adds 12 more points (90%), mostly on Kannada (71.9 → 88.5), on catching NOT ELIGIBLE cases (65.3 → 85.3) and on
answering in the farmer's language (79.5 → 96.0). The control writes slightly better reasons (76.5% vs 71.0%), so
fully usable answers go 58.5% → 65.0%.

## Training

- **Data:** `train_v1`, 1,270 rows = 644 hand-built questions from 102 rule templates + 626 questions reworded by
  Adaption Adaptive Data (only those that kept every number and the language).
  Every answer is the hand-verified 7-line answer; Adaption's regenerated answers were **not** used because they
  changed the eligibility decision in 15% of rows. 56% Kannada / 44% English.
- **Prompt at training:** fixed system prompt + the farmer's question. **At answer time** `infer.py` adds the
  official rule card of the scheme named in the question to the system prompt (this is how the 90% was measured).
- **AutoScientist:** Instruction tuning (SFT, loss on answers only), LoRA r32 / α64 on all attention and MLP
  projections. v1's search settled on 5 epochs, lr 2e-4, batch 8, cosine schedule.
- **A second round (v2) was trained but not released.** We put the rule card inside every training prompt and added
  256 drill rows (`train_v2`, 1,526 rows). AutoScientist's judge preferred the base model's long card-based answers
  (base 58 vs adapted 42), so its search kept a very light setting (1 epoch, lr 1e-5, LoRA r8) that barely changed
  the model (loss 1.95 → 1.70). We kept the frozen gold test as the deciding metric and released v1 + rule cards.
- **Sources:** official scheme pages and Karnataka guidelines (listed in the repository's `sources/`).

## Limitations

- **Specialist.** It always answers in the eligibility format; Adaption's general-agriculture eval prefers the base
  model 98-0 for open questions.
- **Kannada reasons** are less reliable than English (59% vs 82% correct reasons, v1 + cards).
- **Rules change.** Amounts, deadlines and guidelines are as captured in December 2026. Raitha Siri's latest
  published guidelines are for 2024-25, so the model answers NEEDS VERIFICATION there.
- **Only 8 schemes**, Karnataka context. Other schemes or states are out of scope.
- Not an official government service; it does not apply on anyone's behalf. Always confirm at the
  Raitha Samparka Kendra, bank or the official portal.

## Links

- Code, data generators, evaluation notebook: https://github.com/iampavank2003-sys/raitha-scheme-navigator
- Kaggle Model (open weights): https://www.kaggle.com/models/pkaisolution/raitha-scheme-navigator-kn
- Kaggle evaluation notebook: https://www.kaggle.com/code/pkaisolution/raitha-scheme-navigator-gold-set-evaluation
- Built with [Adaption](https://adaptionlabs.ai) Adaptive Data, AutoScientist and Visualize.
