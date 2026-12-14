# Control: base Qwen3.5-4B + rule cards (no adapter)

Run: Kaggle notebook `raitha-control-base-model-rule-cards` (= `eval/eval_kaggle_control.ipynb`), GPU T4 x2, bf16,
greedy decoding, 200 gold cases, SHA-256 check passed, `adapter: None`, RULE_CARDS="system". Ran in 3,355 s.

```
===== BASELINE_CARDS =====
n                      200
missing_predictions    0
status_acc_strict      78.0
status_acc_lenient     78.0
format_ok_pct          98.5
lang_match_pct         79.5
no_status_found_pct    0.0
per language (strict): {'en': 83.7, 'kn': 71.9}
per gold status (strict): {'ELIGIBLE': 91.8, 'NEEDS VERIFICATION': 76.9, 'NOT ELIGIBLE': 65.3}
per scheme (strict):
   kcc              80.0
   krishi-bhagya    84.0
   pm-kisan         88.0
   pm-kusum         88.0
   pmfby            72.0
   pmksy-pdmc       52.0
   raitha-siri      68.0
   shc              92.0
confusion (rows = gold, cols = predicted):
                             ELIGIBLE  NOT ELIGIBLE  NEEDS VERIFI          NONE
   ELIGIBLE                        67             0             6             0
   NOT ELIGIBLE                     0            49            26             0
   NEEDS VERIFICATION               8             4            40             0
REASON CHECK (automatic, 87% agreement with hand review):
 reason_ok_pct 76.5 | garbled_pct 0.5 | forbidden_pct 3.0 | mean_recall 0.752 | fully_usable_pct 58.5
```

Reading: rule cards alone lift the base model from 45% to 78%. The released adapter + rule cards reaches 90%;
the gain over this control is mainly Kannada (71.9 → 88.5), NOT ELIGIBLE recall (65.3 → 85.3) and replying in the
question's language (79.5 → 96.0).
