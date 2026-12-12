# AutoScientist v2: what Adaption reported (2026-12-12)

Trained model: `adaption_qwen3_5_4b_raitha_scheme_navigator_ba4cd01b`, finetune job `83393579-0cfa-4166-b77c-a4d51ac475bd`,
experiment `ba4cd01b-5f57-4ad4-b3a6-6bab04c8e572`. Dataset `raitha_scheme_navigator_train_v2` (1,526 rows, every prompt =
official rule card + farmer question). Cost: 0 credits (free-month voucher).

## Recipe
We started AutoScientist from v1's winning recipe (5 epochs, LoRA r32 / alpha 64, lr 5e-5 start).
AutoScientist kept a much lighter config:

```json
{"lora_r": 8, "lora_alpha": 16, "lora_dropout": 0.1, "n_epochs": 1, "learning_rate": 1e-5,
 "batch_size": "max", "lr_scheduler_type": "cosine", "warmup_ratio": 0.06, "train_on_inputs": false,
 "lora_trainable_modules": "k_proj,up_proj,o_proj,q_proj,down_proj,v_proj,gate_proj"}
```

About 20 optimizer steps; train/validation loss moved only from about 1.95 to 1.70
(v1: 110 steps, validation loss 0.014).

## Adaption's automatic judge
- On our task (held-out rows): **base 58, fine-tuned 42** (v1 was fine-tuned 61.5%).
- The "Agriculture Win Rates" chart on this page is a locked Builder-plan placeholder (it shows the same 40/70 on every run), so it is not a result.

## Interpretation and decision
AutoScientist keeps the config with the highest judge win rate against the base model. With the rule card in the prompt
the base model already writes long, card-based answers that the judge prefers to our strict 7-line format, so the
strongly trained candidates lost and the lightest one (closest to the base model) was kept. A loss of 1.70 means the
adapter barely changed the model, so it cannot beat v1 + rule cards on our gold test.

Decision: release **v1 adapter + rule cards at answer time** (gold STATUS 90.0%, fully usable 65.0%).
Lesson recorded: a judge-based search objective can disagree with the task metric; we kept the frozen gold test as the
deciding metric.
