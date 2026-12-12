# Rule-card grounding test: v1 adapter + rule card in the system prompt

Run: Kaggle notebook62aa25accc, Version 2 "v1 + rule cards", 2026-12-12, GPU T4 x2, bf16, greedy,
same 200 frozen gold cases (SHA ok), same adapter as finetuned_v1. Only change: the scheme's
rule card (eval/rule_cards.json, built from sources/ only) is added to the system prompt
(RULE_CARDS="system"). Runtime 3,386 s.

## Headline

| Metric | Baseline | v1 | v1 + cards |
|---|---|---|---|
| Status accuracy | 45.0 | 81.0 | **90.0** |
| English / Kannada | 51.0 / 38.5 | 78.8 / 83.3 | 91.3 / 88.5 |
| ELIGIBLE recall | – | 90.4 | 98.6 |
| NOT ELIGIBLE recall | 21.3 | 78.7 | 85.3 |
| NEEDS VERIFICATION recall | 90.4 | 71.2 | 84.6 |
| False ELIGIBLE (said eligible, wasn't) | 8 | 17 | **8** |
| NOT ELIGIBLE called ELIGIBLE | – | 6 | **0** |
| Format OK | 92.5 | 100 | 100 |
| Language match | 67.5 | 97.5 | 96.0 |
| Reason OK (automatic checker) | – | 47.0 | **71.0** |
| Reason has a forbidden (known-wrong) claim | – | 27.0 | **7.0** |
| Reason garbled | – | 4.0 | 4.0 |
| Concept recall vs gold reason | – | 0.609 | 0.718 |
| **Fully usable** (status right + reason OK) | – | 42.0 | **65.0** |

The automatic reason checker agrees with the hand review on 87% of v1 rows (eval/reason_check.py).

## Per scheme

| Scheme | Status v1 | Status +cards | Reason OK v1 | Reason OK +cards |
|---|---|---|---|---|
| PM-KISAN | 92 | 92 | 48 | 60 |
| PMFBY | 92 | 92 | 64 | 84 |
| KCC | 68 | 88 | 44 | 60 |
| Soil Health Card | 88 | 100 | 64 | 76 |
| PMKSY-PDMC | 76 | 76 | 52 | 88 |
| PM-KUSUM | 88 | 100 | 24 | 52 |
| Krishi Bhagya | 88 | 92 | 36 | 76 |
| Raitha Siri | 56 | 80 | 44 | 72 |

Reason OK by language: English 47.1 -> 81.7, Kannada 46.9 -> 59.4.

## Confusion (rows = gold, cols = predicted)

| | ELIGIBLE | NOT ELIGIBLE | NEEDS VERIFICATION |
|---|---|---|---|
| ELIGIBLE (73) | 72 | 0 | 1 |
| NOT ELIGIBLE (75) | 0 | 64 | 11 |
| NEEDS VERIFICATION (52) | 8 | 0 | 44 |

## What is still weak

- Kannada reasons (59% OK vs 82% English).
- PM-KUSUM reasons (52%) and PM-KISAN / KCC reasons (60%).
- 8 NEEDS VERIFICATION cases answered ELIGIBLE (sample seen: Raitha Siri, where the
  guidelines are stale, so the answer should be "needs verification").
- 11 NOT ELIGIBLE cases softened to NEEDS VERIFICATION (safe direction, but not right).

## Meaning

Grounding alone, with no retraining, lifts status accuracy 81 -> 90 and fully usable answers
42 -> 65, and removes every "not eligible -> eligible" error. Rule cards are part of the
product from now on. v2 (trained with the card in the user message) is next; it must beat
these numbers to replace v1 + cards.

Prediction files: Kaggle Output tab of Version 2 (finetuned_v1_cards_predictions.jsonl,
finetuned_v1_cards_report.json); numbers above copied from the run log.
