# finetuned_v1: REASON quality review (2026-12-12)

The automatic eval (finetuned_v1_report.md) scores only the STATUS line: **81.0%** (baseline 45.0%).
This review reads the REASON line of all 200 gold answers by hand, against the gold reason and the official sources in `sources/*.md`.

- Sheet with every verdict and note: `finetuned_v1_reason_review.csv` (columns `reason_verdict`, `reviewer_note`)
- Verdicts are recorded in `eval/reason_verdicts_v1.py`; sheet builder `eval/review_reasons.py`

## Verdict scale

| Verdict | Meaning |
|---|---|
| CORRECT | states the right rule for this question, nothing false |
| PARTLY | core rule right, but vague, misses the deciding condition, or adds a small unsupported detail |
| WRONG | states a rule or number the official source contradicts, or a rule from another scheme |
| GARBLED | unreadable, broken Kannada, or English in a Kannada answer |

## Headline numbers

| Measure | Result |
|---|---|
| STATUS correct (automatic) | 162 / 200 = **81.0%** |
| REASON correct | 59 / 200 = 29.5% |
| REASON correct or partly correct | 104 / 200 = 52.0% |
| REASON wrong | 83 / 200 = **41.5%** |
| REASON garbled | 13 / 200 = 6.5% |
| **Fully usable answer** (status right AND reason correct/partly) | 88 / 200 = **44.0%** |
| Fully correct answer (status right AND reason correct) | 56 / 200 = 28.0% |
| Status right but reason wrong or garbled | 74 / 162 = 45.7% of the "right" answers |

**Plain reading:** the model usually picks the right label, but in almost half of those answers it explains it with a made-up or wrong rule.
A farmer acting on the explanation could be misled even when the label is right.

## By scheme (good = CORRECT + PARTLY)

| Scheme | Correct | Partly | Wrong | Garbled | Good |
|---|---|---|---|---|---|
| PM-KISAN | 8 | 9 | 7 | 1 | 68% |
| PMFBY | 9 | 8 | 8 | 0 | 68% |
| Soil Health Card | 10 | 7 | 5 | 3 | 68% |
| PMKSY-PDMC | 8 | 6 | 11 | 0 | 56% |
| Raitha Siri | 9 | 5 | 8 | 3 | 56% |
| KCC | 7 | 3 | 12 | 3 | 40% |
| Krishi Bhagya | 4 | 4 | 15 | 2 | 32% |
| PM-KUSUM | 4 | 3 | 17 | 1 | **28%** |

| Language | Correct | Partly | Wrong | Garbled | Good |
|---|---|---|---|---|---|
| English (104) | 43 | 20 | 41 | 0 | 61% |
| Kannada (96) | 16 | 25 | 42 | 13 | **43%** |

## Error types (with examples)

1. **Component mix-ups (PM-KUSUM).** It swaps Components A, B and C: "with grid power you must apply under Component A" (gold-132, 142; the source says C), "Component C covers diesel pumps" (146, 150), "50 HP" (127; the source says 7.5 HP), and "5 km to 20 km" (140).
2. **Rules leaking across schemes.** PM-KUSUM "Component-A / 500 kW" text appears in drip-subsidy answers (106, 108, 112, 114) and in a Krishi Bhagya answer (168).
3. **Invented numbers.** These include:
   - PMFBY premium "5% Rabi / 10% Kharif" (036); the source says 1.5% / 2% / 5%.
   - Krishi Bhagya "1-hectare catchment" (157, 165; the source says 1 acre), "general farmers need 2 acres" (169, 174, 175), "40% on lining" (159; the source says 80%) and "Rs 12,000" (163).
   - Raitha Siri "eight / 12 millets" (184, 200); there are six.
4. **Reversed rules.**
   - Group D / MTS staff are said to be excluded from PM-KISAN (017, 023, 024); they are the exception.
   - Professionals are said to be "not excluded if farmers" (013).
   - Drip subsidy rates are swapped, 55% vs 45% (119).
5. **Money rules a middleman could exploit.** "Rs 50 fee" and "you pay the lab fees" for the Soil Health Card test (087, 090, 095); the test is free. "No mortgage required" for any KCC loan (055).
6. **Age rules (KCC).** "No age limit" (057), "75-85 eligible with approval" (072), "a guardian can apply for a minor" (073).
7. **Eligible crops called ineligible (Raitha Siri).** Haraka/kodo (177) and proso (184) are both on the list of six.
8. **Kannada quality.**
   - 7 Kannada answers switch into English.
   - Some contain broken words, and one contains a Chinese character (091).
   - Kannada reasons are wrong about twice as often as English ones.

## Where the errors come from

- **Not from our training data.** train_v1.jsonl (1,270 rows) was searched for the wrong phrases ("need 2 acres", "1-hectare", "Rs 50" fee, "50 HP", "eight eligible", "12 millets", "no age limit", "Pay Later", and others): **0 hits**.
- No PM-KUSUM component text appears in other schemes' training answers.
- The model has learned the **format** and the **label** well, but it **makes up the facts** in the reason.
- This is typical of a small (4B) model trained on many rephrased answers.
  - The low validation loss (0.014) was inflated: each question appears twice (original + rephrased), so validation shared answers with training.
  - It shows memorised wording, not learned rules.

## Recommendation

**Do not publish v1 as a model that explains eligibility correctly.** Its 81% label accuracy is real, but 41.5% of its reasons are wrong, worst for PM-KUSUM, Krishi Bhagya, KCC and Kannada.

Two fixes, which can be combined:

1. **Grounding (no credits).** Put a short official "rule card" for each scheme, taken from `sources/*.md`, into the prompt at answer time. Re-run the same Kaggle eval to measure the effect.
   - It costs only free Kaggle GPU time, about 1 hour.
   - It is the usual fix for a small model that invents facts.
2. **v2 training data (AutoScientist).** New rows written from `sources/*.md`, never from gold answers or gold mistakes.
   - Each rule gets one fixed, exact reason sentence, repeated across many new question templates, so the model learns the fact and not just a paraphrase.
   - Extra rows go to PM-KUSUM components, Krishi Bhagya numbers, KCC age/security and the six Raitha Siri millets.
   - More Kannada rows, and no English in Kannada reasons.
   - Gate: the existing overlap check against gold must still pass.

Either way, the release needs an automatic REASON check, so v2 can be compared with v1 without another hand review. It would check rule key-facts per scheme plus a forbidden-claims list built from the error types above (types only, not gold rows).

Whatever is published must report the reason numbers above honestly in the model card.
