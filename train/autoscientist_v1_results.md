# AutoScientist v1: what Adaption reported (2026-12-10)

Trained model: `adaption_qwen3_5_4b_raitha_scheme_navigator_a3fd3e88` (LoRA on Qwen/Qwen3.5-4B), job `2f6f341b-bc7d-478c-9983-2e210a70922a`. Cost: 0 credits (free-month voucher).

## Recipe AutoScientist picked (full JSON: `autoscientist_v1_config.json`)
Our starting recipe was 3 epochs at lr 5e-5. AutoScientist moved to **5 epochs, lr 2e-4**, batch 8, LoRA r32 / alpha 64 / dropout 0.05,
all attention + MLP projections, cosine schedule, warmup 0.08, loss on answers only (train_on_inputs = false).

## Training curve (110 steps)
| step | train loss | val loss |
|---|---|---|
| 1 | 2.163 | - |
| 22 | - | 0.196 |
| 44 | - | 0.065 |
| 66 | - | 0.027 |
| 88 | - | 0.016 |
| 110 | 0.002 | 0.014 |

Val loss is very low. Caution: the 1,270 rows contain each question twice (original + reworded) with the same answer,
so Adaption's validation split likely shares answers with training. Low val loss here shows it learned the format, not that it generalises.
The real test is our untouched 200-question gold set.

## Adaption's automatic judge
- **Our task (held-out rows):** fine-tuned wins 69, base wins 41, ties 12 → fine-tuned win rate **61.5%**.
- **General agriculture questions (domain eval):** base wins 98, fine-tuned 0, ties 2. Expected: the model now always answers in the
  fixed 7-line eligibility format, even for general questions. It is a specialist, not a general chatbot. Mention this honestly in the model card.
