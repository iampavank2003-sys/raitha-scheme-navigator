"""
Raitha Scheme Navigator - TRAINING SET v2 (2026-12-12).

Why v2: the hand review of finetuned_v1 (eval/results/finetuned_v1_reason_review.md) found the STATUS
right 81% of the time but 41.5% of REASON lines wrong (invented numbers, PM-KUSUM components swapped,
Group D exception inverted, ...). None of the wrong facts were in train_v1, so the model mixes facts up.

v2 changes:
 1. GROUNDING: every prompt = official rule card(s) for the scheme named in the question + the question
    (eval/rule_cards.json, written only from sources/*.md; same text the app/eval gives at answer time,
    built by eval/rule_cards.grounded_user). The model learns to copy facts from the card.
 2. RULE DRILLS: 32 new templates for the rule confusions seen in v1 (error TYPES only - never a gold
    question or a gold mistake). Situations, wording and numbers are new; check_overlap.py gates them.
 3. All 1,270 train_v1 rows are kept (questions unchanged), now with their rule card.

Run:  python make_train_v2.py
Out:  train_v2.jsonl (full records, incl. 'question'), train_v2.csv (prompt, completion for Adaption)
"""
import csv, json, random, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "gold")); sys.path.insert(0, str(HERE.parent / "eval"))
import make_train_seed as m                      # build(), fillers, T(), ACRES, CROPS, CATS, MILLETS
from make_train_seed import T, E, N, V
import rule_cards

m.rng.seed(20261212)
CARDS = rule_cards.load_cards()

ch = m.ch
HP = ch("hp", [3, 5, 7.5])
YRS = ch("y", [2, 3, 4, 5])
BIG = ch("a", [1.5, 2, 3])
CROP_P = [{"crop": c, "crop_kn": k, "season": s, "season_kn": sk, "p": p} for c, k, s, sk, p in
          [("groundnut", "ಶೇಂಗಾ", "Kharif", "ಮುಂಗಾರು", "2"), ("green gram", "ಹೆಸರು", "Kharif", "ಮುಂಗಾರು", "2"),
           ("sunflower", "ಸೂರ್ಯಕಾಂತಿ", "Rabi", "ಹಿಂಗಾರು", "1.5"), ("wheat", "ಗೋಧಿ", "Rabi", "ಹಿಂಗಾರು", "1.5")]]
NOT_SIX = [{"bad": b, "bad_kn": k} for b, k in
           [("bajra (sajje)", "ಸಜ್ಜೆ"), ("maize", "ಮೆಕ್ಕೆಜೋಳ"), ("jowar", "ಜೋಳ"), ("ragi", "ರಾಗಿ")]]

D = {}
D["pm-kisan"] = [
    T("v2pk-e1", E,
      "My husband retired as a Group D attender from the Revenue Department and gets a pension of Rs 14,000 a month. The {a} acres we farm are in my name.",
      "ನನ್ನ ಪತಿ ಕಂದಾಯ ಇಲಾಖೆಯಲ್ಲಿ ಗ್ರೂಪ್ ಡಿ ಅಟೆಂಡರ್ ಆಗಿ ನಿವೃತ್ತರಾಗಿದ್ದಾರೆ, ತಿಂಗಳಿಗೆ 14,000 ರೂಪಾಯಿ ಪಿಂಚಣಿ ಬರುತ್ತದೆ. ನಾವು ಸಾಗುವಳಿ ಮಾಡುವ {a} ಎಕರೆ ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ.",
      "Retired Multi Tasking Staff / Class IV / Group D employees are kept out of the exclusion list, so this pension does not disqualify the family; the land is in your name.",
      "ನಿವೃತ್ತ ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ನೌಕರರು ಹೊರಗಿಡುವ ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಈ ಪಿಂಚಣಿಯಿಂದ ಕುಟುಂಬ ಅನರ್ಹವಾಗುವುದಿಲ್ಲ; ಜಮೀನು ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿದೆ.",
      fill=[m.ACRES]),
    T("v2pk-n1", N,
      "I retired as a Group C clerk from the state Revenue Department and get a pension of Rs 18,000 a month. The {a} acres are in my name.",
      "ನಾನು ಕಂದಾಯ ಇಲಾಖೆಯಲ್ಲಿ ಗ್ರೂಪ್ ಸಿ ಗುಮಾಸ್ತನಾಗಿ ನಿವೃತ್ತನಾಗಿದ್ದೇನೆ, ತಿಂಗಳಿಗೆ 18,000 ರೂಪಾಯಿ ಪಿಂಚಣಿ ಬರುತ್ತದೆ. {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ.",
      "Retired government employees (other than MTS / Class IV / Group D) with a monthly pension of Rs 10,000 or more are excluded; a Group C pensioner with Rs 18,000 a month is not eligible.",
      "ತಿಂಗಳಿಗೆ 10,000 ರೂಪಾಯಿ ಅಥವಾ ಹೆಚ್ಚು ಪಿಂಚಣಿ ಪಡೆಯುವ ನಿವೃತ್ತ ಸರ್ಕಾರಿ ನೌಕರರು (ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ) ಅರ್ಹರಲ್ಲ; 18,000 ರೂಪಾಯಿ ಪಿಂಚಣಿಯ ಗ್ರೂಪ್ ಸಿ ನಿವೃತ್ತರು ಈ ಹೊರಗಿಡುವ ನಿಯಮಕ್ಕೆ ಒಳಪಡುತ್ತಾರೆ.",
      fill=[m.ACRES], intro="plain"),
    T("v2pk-e2", E,
      "I work as Multi Tasking Staff (MTS) in a central government post office. The {a} acres are in my name and nobody in my family pays income tax.",
      "ನಾನು ಕೇಂದ್ರ ಸರ್ಕಾರದ ಅಂಚೆ ಕಚೇರಿಯಲ್ಲಿ ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ (MTS) ಆಗಿ ಕೆಲಸ ಮಾಡುತ್ತೇನೆ. {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ, ಕುಟುಂಬದಲ್ಲಿ ಯಾರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
      "Serving Multi Tasking Staff / Class IV / Group D employees do not make the family ineligible; you have land in your name and no other exclusion applies.",
      "ಸೇವೆಯಲ್ಲಿರುವ ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ನೌಕರರಿಂದ ಕುಟುಂಬ ಅನರ್ಹವಾಗುವುದಿಲ್ಲ; ಜಮೀನು ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿದೆ ಮತ್ತು ಬೇರೆ ಯಾವುದೇ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ.",
      fill=[m.ACRES]),
    T("v2pk-n2", N,
      "My wife is a permanent teacher in a government high school. The {a} acres are in my name.",
      "ನನ್ನ ಹೆಂಡತಿ ಸರ್ಕಾರಿ ಪ್ರೌಢಶಾಲೆಯಲ್ಲಿ ಕಾಯಂ ಶಿಕ್ಷಕಿ. {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ.",
      "A family with a serving state government employee is excluded unless the post is MTS / Class IV / Group D; a permanent teacher is not in that exempt group.",
      "ಸೇವೆಯಲ್ಲಿರುವ ರಾಜ್ಯ ಸರ್ಕಾರಿ ನೌಕರರಿರುವ ಕುಟುಂಬ ಅರ್ಹವಲ್ಲ, ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹುದ್ದೆಗೆ ಮಾತ್ರ ವಿನಾಯಿತಿ; ಕಾಯಂ ಶಿಕ್ಷಕಿ ಹುದ್ದೆ ಆ ವಿನಾಯಿತಿಯಲ್ಲಿ ಇಲ್ಲ.",
      fill=[m.ACRES]),
]
D["pmfby"] = [
    T("v2fb-n1", N,
      "Floods destroyed my paddy on {a} acres, and I have already received full compensation for this same loss from the state relief fund.",
      "ನೆರೆಯಿಂದ ನನ್ನ {a} ಎಕರೆ ಭತ್ತ ಹಾಳಾಯಿತು, ಇದೇ ನಷ್ಟಕ್ಕೆ ರಾಜ್ಯ ಪರಿಹಾರ ನಿಧಿಯಿಂದ ಪೂರ್ಣ ಪರಿಹಾರ ಈಗಾಗಲೇ ಸಿಕ್ಕಿದೆ.",
      "Because this same loss was already compensated by the state relief fund, PMFBY will not pay a second claim for it.",
      "ಈ ನಷ್ಟಕ್ಕೆ ರಾಜ್ಯ ಪರಿಹಾರ ನಿಧಿಯಿಂದ ಈಗಾಗಲೇ ಹಣ ಸಿಕ್ಕಿರುವುದರಿಂದ, ಅದೇ ನಷ್ಟಕ್ಕೆ ಫಸಲ್ ಬಿಮಾ ಮತ್ತೊಂದು ಕ್ಲೇಮ್ ಕೊಡುವುದಿಲ್ಲ.",
      fill=[m.ACRES], ask_en="Can I also claim from crop insurance?", ask_kn="ಬೆಳೆ ವಿಮೆಯಿಂದಲೂ ಕ್ಲೇಮ್ ಮಾಡಬಹುದಾ?"),
    T("v2fb-e1", E,
      "I grow {crop} in the {season} season on {a} acres of my own recorded land; the crop is notified for my hobli and enrolment is still open.",
      "ನನ್ನ ಹೆಸರಿನ {a} ಎಕರೆಯಲ್ಲಿ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ {crop_kn} ಬೆಳೆಯುತ್ತೇನೆ; ನಮ್ಮ ಹೋಬಳಿಗೆ ಈ ಬೆಳೆ ಅಧಿಸೂಚಿತವಾಗಿದೆ, ನೋಂದಣಿ ಇನ್ನೂ ತೆರೆದಿದೆ.",
      "You are eligible: a notified crop on your own recorded land within the enrolment window; for {season} food and oilseed crops the farmer pays at most {p}% of the sum insured and the government pays the rest.",
      "ನೀವು ಅರ್ಹರು: ಅಧಿಸೂಚಿತ ಬೆಳೆ, ನಿಮ್ಮ ಹೆಸರಿನ ಜಮೀನು ದಾಖಲೆ, ನೋಂದಣಿ ಅವಧಿ ಇನ್ನೂ ಇದೆ; {season_kn} ಆಹಾರ ಮತ್ತು ಎಣ್ಣೆಕಾಳು ಬೆಳೆಗೆ ರೈತರು ವಿಮಾ ಮೊತ್ತದ ಗರಿಷ್ಠ {p}% ಪ್ರೀಮಿಯಂ ಕಟ್ಟುತ್ತಾರೆ, ಉಳಿದದ್ದನ್ನು ಸರ್ಕಾರ ಭರಿಸುತ್ತದೆ.",
      fill=[m.ACRES, CROP_P], ask_en="Can I join PMFBY, and how much premium will I pay?",
      ask_kn="ನನಗೆ ಫಸಲ್ ಬಿಮಾ ಸಿಗುತ್ತಾ, ಎಷ್ಟು ಪ್ರೀಮಿಯಂ ಕಟ್ಟಬೇಕು?"),
    T("v2fb-n2", N,
      "I registered for crop insurance on the portal and chose 'Pay Later', but I never paid my premium share and the season's last date has passed.",
      "ನಾನು ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಬೆಳೆ ವಿಮೆಗೆ ನೋಂದಾಯಿಸಿ ನಂತರ ಕಟ್ಟುವ ಆಯ್ಕೆ ಮಾಡಿದೆ, ಆದರೆ ನನ್ನ ಪಾಲಿನ ಪ್ರೀಮಿಯಂ ಕಟ್ಟಲೇ ಇಲ್ಲ, ಹಂಗಾಮಿನ ಕೊನೆಯ ದಿನಾಂಕವೂ ಮುಗಿದಿದೆ.",
      "Your premium share was never paid and the last date has passed; without the premium the insurance cover can be cancelled, so the crop is not insured for this season.",
      "ನಿಮ್ಮ ಪಾಲಿನ ಪ್ರೀಮಿಯಂ ಕಟ್ಟಿಲ್ಲ ಮತ್ತು ಕೊನೆಯ ದಿನಾಂಕ ಮುಗಿದಿದೆ; ಪ್ರೀಮಿಯಂ ಕಟ್ಟದಿದ್ದರೆ ವಿಮಾ ರಕ್ಷಣೆ ರದ್ದಾಗಬಹುದು, ಆದ್ದರಿಂದ ಈ ಹಂಗಾಮಿನಲ್ಲಿ ಬೆಳೆಗೆ ವಿಮೆ ಇಲ್ಲ.",
      ask_en="Is my crop insured under PMFBY?", ask_kn="ನನ್ನ ಬೆಳೆಗೆ ಫಸಲ್ ಬಿಮಾ ವಿಮೆ ಇದೆಯಾ?"),
    T("v2fb-e2", E,
      "I cultivate {a} acres as a tenant under a registered written lease, and the {crop} I grow this {season} season is notified for my area; the enrolment window is open.",
      "ನಾನು ನೋಂದಾಯಿತ ಲಿಖಿತ ಗೇಣಿ ಒಪ್ಪಂದದಡಿ {a} ಎಕರೆ ಸಾಗುವಳಿ ಮಾಡುತ್ತೇನೆ; ಈ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ ಬೆಳೆಯುವ {crop_kn} ನಮ್ಮ ಪ್ರದೇಶಕ್ಕೆ ಅಧಿಸೂಚಿತವಾಗಿದೆ, ನೋಂದಣಿ ಅವಧಿ ತೆರೆದಿದೆ.",
      "Tenant farmers with a valid land tenure agreement are covered like owners; your crop is notified for your area and the window is open, so you can enrol.",
      "ಮಾನ್ಯವಾದ ಲಿಖಿತ ಗೇಣಿ ಒಪ್ಪಂದ ಇರುವ ಗೇಣಿದಾರರಿಗೂ ಮಾಲೀಕರಂತೆಯೇ ವಿಮೆ ಸಿಗುತ್ತದೆ; ನಿಮ್ಮ ಬೆಳೆ ನಿಮ್ಮ ಪ್ರದೇಶಕ್ಕೆ ಅಧಿಸೂಚಿತವಾಗಿದೆ ಮತ್ತು ನೋಂದಣಿ ಅವಧಿ ತೆರೆದಿದೆ, ಆದ್ದರಿಂದ ನೋಂದಾಯಿಸಬಹುದು.",
      fill=[m.ACRES, m.CROPS]),
]
D["kcc"] = [
    T("v2kc-n1", N,
      "I am 78 years old and still farm my {a} acres with hired labour. I want a new Kisan Credit Card.",
      "ನನಗೆ 78 ವರ್ಷ, ಕೂಲಿಯವರ ಸಹಾಯದಿಂದ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಇನ್ನೂ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ. ಹೊಸ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಬೇಕು.",
      "A Kisan Credit Card is given only to borrowers aged 18 to 75; at 78 a new card cannot be issued in your name, but a younger family member who cultivates can apply.",
      "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ 18 ರಿಂದ 75 ವರ್ಷದವರಿಗೆ ಮಾತ್ರ; 78 ವರ್ಷದಲ್ಲಿ ನಿಮ್ಮ ಹೆಸರಿಗೆ ಹೊಸ ಕಾರ್ಡ್ ಸಿಗುವುದಿಲ್ಲ, ಕೃಷಿ ಮಾಡುವ ಕುಟುಂಬದ ಕಿರಿಯ ಸದಸ್ಯರು ಅರ್ಜಿ ಹಾಕಬಹುದು.",
      fill=[m.ACRES], intro="plain"),
    T("v2kc-v1", V,
      "I grow sugarcane on {a} acres and need a KCC limit of about Rs 4 lakh. I have no guarantor and I do not want to mortgage my land.",
      "ನಾನು {a} ಎಕರೆಯಲ್ಲಿ ಕಬ್ಬು ಬೆಳೆಯುತ್ತೇನೆ, ಸುಮಾರು 4 ಲಕ್ಷ ರೂಪಾಯಿ KCC ಮಿತಿ ಬೇಕು. ಜಾಮೀನುದಾರರು ಯಾರೂ ಇಲ್ಲ, ಜಮೀನು ಅಡಮಾನ ಇಡಲು ಇಷ್ಟವಿಲ್ಲ.",
      "You are eligible as a farmer, but crops alone are accepted as security only up to Rs 1.6 lakh (Rs 3 lakh with a bank tie-up); above that the bank asks for a land mortgage or a third-party guarantee, so the bank must confirm the current limit and security for Rs 4 lakh.",
      "ರೈತರಾಗಿ ನೀವು ಅರ್ಹರು, ಆದರೆ ಬೆಳೆಯ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ ರೂ.1.6 ಲಕ್ಷದವರೆಗೆ (ಬ್ಯಾಂಕ್ ಟೈ-ಅಪ್ ಇದ್ದರೆ ರೂ.3 ಲಕ್ಷ) ಸಾಲ; ಅದಕ್ಕಿಂತ ಹೆಚ್ಚಿಗೆ ಜಮೀನು ಅಡಮಾನ ಅಥವಾ ಮೂರನೇ ವ್ಯಕ್ತಿಯ ಖಾತರಿ ಬೇಕು, ರೂ.4 ಲಕ್ಷಕ್ಕೆ ಪ್ರಸ್ತುತ ಮಿತಿ ಮತ್ತು ಭದ್ರತೆಯನ್ನು ಬ್ಯಾಂಕ್ ಖಚಿತಪಡಿಸಬೇಕು.",
      fill=[m.ACRES]),
    T("v2kc-e1", E,
      "I cultivate {a} acres on an oral lease from my uncle; there is no written agreement. I am {age}.",
      "ನಾನು ನನ್ನ ಮಾವನಿಂದ ಬಾಯಿಮಾತಿನ ಗೇಣಿಯಲ್ಲಿ {a} ಎಕರೆ ಸಾಗುವಳಿ ಮಾಡುತ್ತೇನೆ, ಲಿಖಿತ ಒಪ್ಪಂದ ಇಲ್ಲ. ನನಗೆ {age} ವರ್ಷ.",
      "Oral lessees are eligible for KCC along with tenant farmers and sharecroppers, and at {age} you are within the 18 to 75 age limit.",
      "ಬಾಯಿಮಾತಿನ ಗೇಣಿದಾರರೂ ಗೇಣಿದಾರರು ಮತ್ತು ಪಾಲು ಬೆಳೆಗಾರರಂತೆ KCC ಗೆ ಅರ್ಹರು; {age} ವರ್ಷದ ನೀವು 18 ರಿಂದ 75 ರ ವಯೋಮಿತಿಯೊಳಗಿದ್ದೀರಿ.",
      fill=[m.ACRES, m.WORK_AGE], intro="plain"),
    T("v2kc-n2", N,
      "I run a mobile phone repair shop in town and do no farming or dairy. I want a KCC loan for my shop.",
      "ನಾನು ಊರಿನಲ್ಲಿ ಮೊಬೈಲ್ ರಿಪೇರಿ ಅಂಗಡಿ ನಡೆಸುತ್ತೇನೆ, ಕೃಷಿಯಾಗಲೀ ಹೈನುಗಾರಿಕೆಯಾಗಲೀ ಮಾಡುವುದಿಲ್ಲ. ಅಂಗಡಿಗಾಗಿ KCC ಸಾಲ ಬೇಕು.",
      "KCC is only for crop farming and allied activities such as dairy, animal husbandry and fisheries; a phone repair shop with no farming does not qualify.",
      "KCC ಬೆಳೆ ಕೃಷಿ ಮತ್ತು ಹೈನುಗಾರಿಕೆ, ಪಶುಸಂಗೋಪನೆ, ಮೀನುಗಾರಿಕೆಯಂತಹ ಸಂಬಂಧಿತ ಚಟುವಟಿಕೆಗಳಿಗೆ ಮಾತ್ರ; ಕೃಷಿ ಇಲ್ಲದ ಮೊಬೈಲ್ ರಿಪೇರಿ ಅಂಗಡಿಗೆ ಸಿಗುವುದಿಲ್ಲ.",
      intro="plain"),
    T("v2kc-e2", E,
      "Five of us tenant farmers in our village have formed a Joint Liability Group, and we want a KCC for the group.",
      "ನಮ್ಮ ಹಳ್ಳಿಯ ಐದು ಜನ ಗೇಣಿದಾರ ರೈತರು ಸೇರಿ ಜಂಟಿ ಹೊಣೆಗಾರಿಕೆ ಗುಂಪು ಮಾಡಿಕೊಂಡಿದ್ದೇವೆ, ಗುಂಪಿಗೆ KCC ಬೇಕು.",
      "Your Joint Liability Group of tenant farmers is eligible for KCC; farmer Self Help Groups also qualify.",
      "ನಿಮ್ಮಂತಹ ಗೇಣಿದಾರ ರೈತರ ಜಂಟಿ ಹೊಣೆಗಾರಿಕೆ ಗುಂಪು KCC ಗೆ ಅರ್ಹ; ರೈತರ ಸ್ವಸಹಾಯ ಗುಂಪುಗಳೂ ಅರ್ಹ."),
]
D["shc"] = [
    T("v2sh-e1", E,
      "At the soil sample camp a person asked me to pay Rs 100 to test the soil of my {a} acres.",
      "ಮಣ್ಣು ಮಾದರಿ ಶಿಬಿರದಲ್ಲಿ ಒಬ್ಬರು ನನ್ನ {a} ಎಕರೆ ಮಣ್ಣು ಪರೀಕ್ಷೆಗೆ 100 ರೂಪಾಯಿ ಕೊಡಿ ಎಂದು ಕೇಳಿದರು.",
      "Every farmer can get the Soil Health Card, and sample collection, testing and the card are paid for by the scheme, so you should not pay anything.",
      "ಪ್ರತಿಯೊಬ್ಬ ರೈತರಿಗೂ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಸಿಗುತ್ತದೆ; ಮಾದರಿ ಸಂಗ್ರಹ, ಪರೀಕ್ಷೆ ಮತ್ತು ಚೀಟಿಯ ವೆಚ್ಚವನ್ನು ಯೋಜನೆಯೇ ಭರಿಸುತ್ತದೆ, ನೀವು ಏನನ್ನೂ ಕೊಡಬೇಕಾಗಿಲ್ಲ.",
      fill=[m.ACRES], ask_en="Do I have to pay, and can I get the Soil Health Card?",
      ask_kn="ನಾನು ಹಣ ಕೊಡಬೇಕಾ, ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಸಿಗುತ್ತಾ?"),
    T("v2sh-v1", V,
      "A factory is close to my field, so along with the Soil Health Card I want the soil tested for lead and arsenic.",
      "ನನ್ನ ಹೊಲದ ಹತ್ತಿರ ಕಾರ್ಖಾನೆ ಇರುವುದರಿಂದ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿಯ ಜೊತೆಗೆ ಮಣ್ಣಿನಲ್ಲಿ ಸೀಸ ಮತ್ತು ಆರ್ಸೆನಿಕ್ ಪರೀಕ್ಷೆಯೂ ಬೇಕು.",
      "You can get the free card, but it reports only 12 parameters (N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC); lead and arsenic are not in that list, so ask the soil testing laboratory whether it can test them.",
      "ನಿಮಗೆ ಉಚಿತ ಚೀಟಿ ಸಿಗುತ್ತದೆ, ಆದರೆ ಅದರಲ್ಲಿ 12 ಅಂಶಗಳು ಮಾತ್ರ (N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC); ಸೀಸ ಮತ್ತು ಆರ್ಸೆನಿಕ್ ಆ ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲ, ಅವುಗಳ ಪರೀಕ್ಷೆ ಸಾಧ್ಯವೇ ಎಂದು ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯದಲ್ಲಿ ಕೇಳಿ."),
    T("v2sh-n1", N,
      "I live in a city flat and grow tomatoes and chillies in pots on my terrace; I have no farm land.",
      "ನಾನು ನಗರದ ಫ್ಲಾಟ್‌ನಲ್ಲಿ ವಾಸಿಸುತ್ತೇನೆ, ತಾರಸಿಯ ಕುಂಡಗಳಲ್ಲಿ ಟೊಮೆಟೊ ಮತ್ತು ಮೆಣಸಿನಕಾಯಿ ಬೆಳೆಯುತ್ತೇನೆ; ಕೃಷಿ ಜಮೀನು ಇಲ್ಲ.",
      "The Soil Health Card is issued to farmers for their farm land; terrace pots in a city flat are not covered.",
      "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿಯನ್ನು ರೈತರಿಗೆ ಅವರ ಕೃಷಿ ಜಮೀನಿಗೆ ನೀಡಲಾಗುತ್ತದೆ; ನಗರದ ಫ್ಲಾಟ್‌ನ ತಾರಸಿಯ ಕುಂಡಗಳು ಇದಕ್ಕೆ ಒಳಪಡುವುದಿಲ್ಲ.",
      intro="plain"),
]
D["pmksy-pdmc"] = [
    T("v2pd-e1", E,
      "I have 20 acres of arecanut and want drip irrigation on all of it. I have Aadhaar and will buy a BIS-marked system.",
      "ನನ್ನ 20 ಎಕರೆ ಅಡಿಕೆ ತೋಟಕ್ಕೆ ಪೂರ್ತಿ ಹನಿ ನೀರಾವರಿ ಬೇಕು. ಆಧಾರ್ ಇದೆ, BIS ಗುರುತಿನ ವ್ಯವಸ್ಥೆ ಖರೀದಿಸುತ್ತೇನೆ.",
      "You are eligible, but subsidy is given only up to 5 hectares (about 12.4 acres) per beneficiary, so the rest of your 20 acres gets no subsidy; farmers above small/marginal size get the 45% central pattern.",
      "ನೀವು ಅರ್ಹರು, ಆದರೆ ಸಹಾಯಧನ ಪ್ರತಿ ಫಲಾನುಭವಿಗೆ 5 ಹೆಕ್ಟೇರ್ (ಸುಮಾರು 12.4 ಎಕರೆ) ವರೆಗೆ ಮಾತ್ರ, ನಿಮ್ಮ 20 ಎಕರೆಯ ಉಳಿದ ಭಾಗಕ್ಕೆ ಸಹಾಯಧನ ಇಲ್ಲ; ಸಣ್ಣ/ಅತಿಸಣ್ಣ ವರ್ಗಕ್ಕಿಂತ ದೊಡ್ಡ ರೈತರಿಗೆ ಕೇಂದ್ರ ಮಾದರಿ 45%."),
    T("v2pd-e2", E,
      "I am a small farmer growing vegetables on 3.5 acres; my Aadhaar is linked to my bank account and I will buy a BIS-marked sprinkler set.",
      "ನಾನು 3.5 ಎಕರೆಯಲ್ಲಿ ತರಕಾರಿ ಬೆಳೆಯುವ ಸಣ್ಣ ರೈತ; ಆಧಾರ್ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ ಜೋಡಣೆಯಾಗಿದೆ, BIS ಗುರುತಿನ ತುಂತುರು ಸೆಟ್ ಖರೀದಿಸುತ್ತೇನೆ.",
      "All farmers qualify, and as a small farmer you get the higher 55% subsidy (central pattern; other farmers get 45%), paid by DBT to your Aadhaar-linked account; ask the RSK for the current Karnataka top-up.",
      "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು; ಸಣ್ಣ ರೈತರಾಗಿ ನಿಮಗೆ ಹೆಚ್ಚಿನ 55% ಸಹಾಯಧನ (ಕೇಂದ್ರ ಮಾದರಿ; ಇತರ ರೈತರಿಗೆ 45%) ಆಧಾರ್ ಜೋಡಿತ ಖಾತೆಗೆ DBT ಮೂಲಕ ಸಿಗುತ್ತದೆ; ಕರ್ನಾಟಕದ ಪ್ರಸ್ತುತ ಹೆಚ್ಚುವರಿ ದರವನ್ನು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಕೇಳಿ."),
    T("v2pd-n1", N,
      "Drip was installed with subsidy on this same survey number {y} years ago, and now I want a subsidised sprinkler set for the same land.",
      "ಇದೇ ಸರ್ವೆ ನಂಬರ್‌ಗೆ {y} ವರ್ಷದ ಹಿಂದೆ ಸಹಾಯಧನದಲ್ಲಿ ಹನಿ ನೀರಾವರಿ ಹಾಕಲಾಗಿದೆ; ಈಗ ಅದೇ ಜಮೀನಿಗೆ ಸಹಾಯಧನದ ತುಂತುರು ಸೆಟ್ ಬೇಕು.",
      "Subsidised micro irrigation (drip or sprinkler) on the same land is allowed only once every 7 years; only {y} years have passed, so it cannot be given again yet.",
      "ಒಂದೇ ಜಮೀನಿಗೆ ಸಹಾಯಧನದ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ (ಹನಿ ಅಥವಾ ತುಂತುರು) 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಮಾತ್ರ; ಕೇವಲ {y} ವರ್ಷ ಕಳೆದಿರುವುದರಿಂದ ಈಗ ಮತ್ತೆ ಸಿಗುವುದಿಲ್ಲ.",
      fill=[YRS]),
]
D["pm-kusum"] = [
    T("v2ku-e1", E,
      "Our Farmer Producer Organisation owns 5 acres of rocky, uncultivable land about 2 km from the electricity sub-station. We want to set up a 1 MW solar plant and sell the power.",
      "ನಮ್ಮ ರೈತ ಉತ್ಪಾದಕ ಸಂಸ್ಥೆಗೆ (FPO) ವಿದ್ಯುತ್ ಉಪಕೇಂದ್ರದಿಂದ ಸುಮಾರು 2 ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ 5 ಎಕರೆ ಕಲ್ಲಿನ, ಕೃಷಿಗೆ ಯೋಗ್ಯವಲ್ಲದ ಜಮೀನು ಇದೆ. ಅಲ್ಲಿ 1 MW ಸೋಲಾರ್ ಘಟಕ ಹಾಕಿ ವಿದ್ಯುತ್ ಮಾರಬೇಕು.",
      "This is Component A: FPOs can set up a 500 kW to 2 MW grid-connected plant on barren land within 5 km of a sub-station, and the DISCOM buys the power; your 1 MW plant 2 km away fits.",
      "ಇದು ಘಟಕ-ಎ: FPO ಗಳು ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿನ ಬಂಜರು ಜಮೀನಿನಲ್ಲಿ 500 kW ನಿಂದ 2 MW ವಿದ್ಯುತ್ ಘಟಕ ಹಾಕಬಹುದು, ವಿದ್ಯುತ್ತನ್ನು ಎಸ್ಕಾಂ ಖರೀದಿಸುತ್ತದೆ; 2 ಕಿ.ಮೀ. ದೂರದ ನಿಮ್ಮ 1 MW ಘಟಕ ಈ ನಿಯಮಕ್ಕೆ ಒಳಪಡುತ್ತದೆ.",
      intro="plain"),
    T("v2ku-n1", N,
      "My 5 HP borewell pump runs on an ESCOM grid connection with the RR number in my name. A friend told me to apply for a new standalone solar pump under Component B.",
      "ನನ್ನ 5 HP ಬೋರ್‌ವೆಲ್ ಪಂಪ್ ಎಸ್ಕಾಂ ವಿದ್ಯುತ್ ಸಂಪರ್ಕದಲ್ಲಿ ನಡೆಯುತ್ತದೆ, RR ಸಂಖ್ಯೆ ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ. ಘಟಕ-ಬಿ ಯಡಿ ಹೊಸ ಸ್ವತಂತ್ರ ಸೋಲಾರ್ ಪಂಪ್‌ಗೆ ಅರ್ಜಿ ಹಾಕು ಎಂದು ಸ್ನೇಹಿತ ಹೇಳಿದ.",
      "Component B is only for off-grid farms or replacing diesel pumps. Your pump already has a grid connection, so the right option is Component C, which solarises an existing grid pump up to 7.5 HP.",
      "ಘಟಕ-ಬಿ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಹೊಲಗಳಿಗೆ ಅಥವಾ ಡೀಸೆಲ್ ಪಂಪ್ ಬದಲಿಗೆ ಮಾತ್ರ. ನಿಮ್ಮ ಪಂಪ್‌ಗೆ ಈಗಾಗಲೇ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇರುವುದರಿಂದ ನಿಮಗೆ ಸರಿಯಾದದ್ದು ಘಟಕ-ಸಿ, ಅದು 7.5 HP ವರೆಗಿನ ಈಗಿರುವ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ನ್ನು ಸೋಲಾರ್ ಮಾಡುತ್ತದೆ.",
      ask_en="Can I get the Component B solar pump?", ask_kn="ನನಗೆ ಘಟಕ-ಬಿ ಸೋಲಾರ್ ಪಂಪ್ ಸಿಗುತ್ತಾ?"),
    T("v2ku-e2", E,
      "My {hp} HP pump has an ESCOM grid connection in my own name. I want to put solar panels on it, use the power for irrigation and sell the extra.",
      "ನನ್ನ {hp} HP ಪಂಪ್‌ಗೆ ನನ್ನ ಹೆಸರಿನಲ್ಲಿ ಎಸ್ಕಾಂ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇದೆ. ಅದಕ್ಕೆ ಸೋಲಾರ್ ಪ್ಯಾನೆಲ್ ಹಾಕಿ ನೀರಾವರಿಗೆ ಬಳಸಿ, ಉಳಿದ ವಿದ್ಯುತ್ ಮಾರಬೇಕು.",
      "Component C solarises an existing grid-connected pump up to 7.5 HP; you use the power for irrigation, sell the surplus to the DISCOM, and pay 40% of the cost (Centre 30% + State 30%).",
      "ಘಟಕ-ಸಿ ಯಡಿ 7.5 HP ವರೆಗಿನ ಈಗಿರುವ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ನ್ನು ಸೋಲಾರ್ ಮಾಡಲಾಗುತ್ತದೆ; ವಿದ್ಯುತ್ತನ್ನು ನೀರಾವರಿಗೆ ಬಳಸಿ ಹೆಚ್ಚುವರಿಯನ್ನು ಎಸ್ಕಾಂಗೆ ಮಾರಬಹುದು, ವೆಚ್ಚದ 40% ನೀವು ಕಟ್ಟಬೇಕು (ಕೇಂದ್ರ 30% + ರಾಜ್ಯ 30%).",
      fill=[HP]),
    T("v2ku-n2", N,
      "I have only a new open well with no pump and no electricity connection yet. I want to apply under Component C.",
      "ನನಗೆ ಹೊಸ ತೆರೆದ ಬಾವಿ ಮಾತ್ರ ಇದೆ, ಪಂಪ್ ಇಲ್ಲ, ವಿದ್ಯುತ್ ಸಂಪರ್ಕವೂ ಇನ್ನೂ ಇಲ್ಲ. ಘಟಕ-ಸಿ ಯಡಿ ಅರ್ಜಿ ಹಾಕಬೇಕು.",
      "Component C is only for solarising a pump that already has a grid connection, and you have neither a pump nor a connection, so it does not apply; a standalone off-grid pump comes under Component B.",
      "ಘಟಕ-ಸಿ ಈಗಾಗಲೇ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇರುವ ಪಂಪ್‌ನ ಸೋಲಾರೀಕರಣಕ್ಕೆ ಮಾತ್ರ, ನಿಮಗೆ ಪಂಪ್ ಮತ್ತು ಸಂಪರ್ಕ ಎರಡೂ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಅದು ಅನ್ವಯಿಸುವುದಿಲ್ಲ; ಸ್ವತಂತ್ರ ಆಫ್-ಗ್ರಿಡ್ ಪಂಪ್ ಘಟಕ-ಬಿ ಯಡಿ ಬರುತ್ತದೆ.",
      ask_en="Can I get PM-KUSUM Component C?", ask_kn="ನನಗೆ ಪಿಎಂ-ಕುಸುಮ್ ಘಟಕ-ಸಿ ಸಿಗುತ್ತಾ?"),
    T("v2ku-e3", E,
      "My farm is far from any power line and I run a {hp} HP diesel pump. I want a standalone solar pump instead.",
      "ನನ್ನ ಹೊಲ ವಿದ್ಯುತ್ ಮಾರ್ಗದಿಂದ ತುಂಬಾ ದೂರ ಇದೆ, {hp} HP ಡೀಸೆಲ್ ಪಂಪ್ ಬಳಸುತ್ತೇನೆ. ಅದರ ಬದಲು ಸ್ವತಂತ್ರ ಸೋಲಾರ್ ಪಂಪ್ ಬೇಕು.",
      "Component B gives standalone off-grid solar pumps up to 7.5 HP to replace diesel pumps; in Karnataka the Centre and State pay 30% each and you pay 40%.",
      "ಘಟಕ-ಬಿ ಯಡಿ ಡೀಸೆಲ್ ಪಂಪ್ ಬದಲಿಗೆ 7.5 HP ವರೆಗಿನ ಸ್ವತಂತ್ರ ಆಫ್-ಗ್ರಿಡ್ ಸೋಲಾರ್ ಪಂಪ್ ಸಿಗುತ್ತದೆ; ಕರ್ನಾಟಕದಲ್ಲಿ ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ತಲಾ 30%, ನೀವು 40% ಕಟ್ಟಬೇಕು.",
      fill=[HP]),
    T("v2ku-n3", N,
      "I want to cover my {a} acres of irrigated farm land with ordinary ground-mounted solar panels under Component A and stop farming there.",
      "ನನ್ನ {a} ಎಕರೆ ನೀರಾವರಿ ಕೃಷಿ ಜಮೀನನ್ನು ಘಟಕ-ಎ ಯಡಿ ಸಾಮಾನ್ಯ ನೆಲದ ಸೋಲಾರ್ ಪ್ಯಾನೆಲ್‌ಗಳಿಂದ ಮುಚ್ಚಿ ಅಲ್ಲಿ ಕೃಷಿ ನಿಲ್ಲಿಸಬೇಕು ಎಂದುಕೊಂಡಿದ್ದೇನೆ.",
      "Component A does not allow covering irrigated farm land with ordinary panels and stopping farming; on farm land only raised panels with spacing that let crops continue are allowed, and ground-mounted plants are for barren land.",
      "ನೀರಾವರಿ ಕೃಷಿ ಜಮೀನನ್ನು ಸಾಮಾನ್ಯ ಪ್ಯಾನೆಲ್‌ಗಳಿಂದ ಮುಚ್ಚಿ ಕೃಷಿ ನಿಲ್ಲಿಸಲು ಘಟಕ-ಎ ಅವಕಾಶ ಕೊಡುವುದಿಲ್ಲ; ಕೃಷಿ ಜಮೀನಿನಲ್ಲಿ ಬೆಳೆ ಮುಂದುವರಿಯುವಂತೆ ಎತ್ತರದ ಕಂಬಗಳ ಮೇಲೆ ಅಂತರವಿಟ್ಟ ಪ್ಯಾನೆಲ್ ಮಾತ್ರ, ನೆಲದ ಘಟಕಗಳು ಬಂಜರು ಜಮೀನಿಗೆ.",
      fill=[m.ACRES], ask_en="Is this allowed under PM-KUSUM?", ask_kn="ಪಿಎಂ-ಕುಸುಮ್ ಅಡಿ ಇದಕ್ಕೆ ಅವಕಾಶ ಇದೆಯಾ?"),
]
D["krishi-bhagya"] = [
    T("v2kb-e1", E,
      "I have {a} acres of dry land in a single survey number, and I have never received a farm pond or a pump set from any scheme. I am in the general category.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ನನಗೆ {a} ಎಕರೆ ಒಣ ಜಮೀನು ಇದೆ, ಯಾವ ಯೋಜನೆಯಲ್ಲೂ ಕೃಷಿ ಹೊಂಡ ಅಥವಾ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದಿಲ್ಲ. ನಾನು ಸಾಮಾನ್ಯ ವರ್ಗ.",
      "You have at least 1 acre in one survey number and no earlier pond, so you qualify; general farmers get 80% subsidy on bunding, the pond, lining and the pump set, and 40% on the mandatory GI wire fencing.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದೆ ಮತ್ತು ಹಿಂದೆ ಹೊಂಡ ಪಡೆದಿಲ್ಲ, ಆದ್ದರಿಂದ ನೀವು ಅರ್ಹರು; ಸಾಮಾನ್ಯ ವರ್ಗದ ರೈತರಿಗೆ ಬದು, ಹೊಂಡ, ಪಾಲಿಥಿನ್ ಹೊದಿಕೆ ಮತ್ತು ಪಂಪ್‌ಸೆಟ್‌ಗೆ 80%, ಕಡ್ಡಾಯ ತಂತಿ ಬೇಲಿಗೆ 40% ಸಹಾಯಧನ.",
      fill=[BIG]),
    T("v2kb-e2", E,
      "I am a {cat} farmer with {a} acres in one survey number, and I have not received a farm pond so far.",
      "ನಾನು {cat_kn} ರೈತ, ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ಇಲ್ಲಿಯವರೆಗೆ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
      "You meet the land rule (at least 1 acre in one survey number) and have no earlier pond; as an SC/ST farmer you get 90% subsidy on the pond, lining, bunding and pump set, and 50% on fencing.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ನಿಯಮ ಪೂರೈಸುತ್ತೀರಿ ಮತ್ತು ಹಿಂದೆ ಹೊಂಡ ಪಡೆದಿಲ್ಲ; ಪರಿಶಿಷ್ಟ ಜಾತಿ/ಪಂಗಡದ ರೈತರಾಗಿ ಹೊಂಡ, ಹೊದಿಕೆ, ಬದು ಮತ್ತು ಪಂಪ್‌ಸೆಟ್‌ಗೆ 90%, ಬೇಲಿಗೆ 50% ಸಹಾಯಧನ.",
      fill=[m.CATS, BIG]),
    T("v2kb-n1", N,
      "A farm pond was dug on my land under MGNREGA four years ago. Now I want a bigger pond under Krishi Bhagya.",
      "ನಾಲ್ಕು ವರ್ಷದ ಹಿಂದೆ ನರೇಗಾ ಯೋಜನೆಯಲ್ಲಿ ನನ್ನ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ತೋಡಲಾಗಿದೆ. ಈಗ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ದೊಡ್ಡ ಹೊಂಡ ಬೇಕು.",
      "A farmer who already received a farm pond under any scheme in an earlier year, including MGNREGA, cannot get another pond under Krishi Bhagya.",
      "ಹಿಂದಿನ ವರ್ಷದಲ್ಲಿ ನರೇಗಾ ಸೇರಿದಂತೆ ಯಾವುದೇ ಯೋಜನೆಯಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಪಡೆದ ರೈತರಿಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಮತ್ತೊಂದು ಹೊಂಡ ಸಿಗುವುದಿಲ್ಲ."),
    T("v2kb-v1", V,
      "I own exactly 0.5 acre. Rainwater from the hill slope above also flows into my field, but nobody has measured that catchment area.",
      "ನನಗೆ ಸರಿಯಾಗಿ 0.5 ಎಕರೆ ಇದೆ. ಮೇಲಿನ ಗುಡ್ಡದಿಂದ ಮಳೆನೀರು ನನ್ನ ಹೊಲಕ್ಕೆ ಹರಿದು ಬರುತ್ತದೆ, ಆದರೆ ಆ ಜಲಾನಯನ ಪ್ರದೇಶವನ್ನು ಯಾರೂ ಅಳೆದಿಲ್ಲ.",
      "With 0.5 acre you can get only a small pond (10x10x3 m or 12x12x3 m), and only if the total catchment including your land is at least 1 acre; the field pre-inspection must measure it.",
      "0.5 ಎಕರೆ ಇದ್ದರೆ ಸಣ್ಣ ಹೊಂಡ (10x10x3 ಮೀ ಅಥವಾ 12x12x3 ಮೀ) ಮಾತ್ರ, ಅದೂ ನಿಮ್ಮ ಜಮೀನು ಸೇರಿ ಒಟ್ಟು ಜಲಾನಯನ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದ್ದರೆ; ಇದನ್ನು ಕ್ಷೇತ್ರ ಪೂರ್ವ ಪರಿಶೀಲನೆಯಲ್ಲಿ ಅಳೆಯಬೇಕು."),
    T("v2kb-n2", N,
      "I got a solar pump set from the Horticulture Department two years ago. Along with a Krishi Bhagya pond, I want another pump set.",
      "ಎರಡು ವರ್ಷದ ಹಿಂದೆ ತೋಟಗಾರಿಕೆ ಇಲಾಖೆಯಿಂದ ಸೋಲಾರ್ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದಿದ್ದೇನೆ. ಕೃಷಿ ಭಾಗ್ಯ ಹೊಂಡದ ಜೊತೆ ಇನ್ನೊಂದು ಪಂಪ್‌ಸೆಟ್ ಬೇಕು.",
      "Farmers who already received a diesel, petrol or solar pump set under another department's scheme are not given a pump set again under Krishi Bhagya; the pond itself can still be considered if you meet the land rule.",
      "ಬೇರೆ ಇಲಾಖೆಯ ಯೋಜನೆಯಲ್ಲಿ ಡೀಸೆಲ್, ಪೆಟ್ರೋಲ್ ಅಥವಾ ಸೋಲಾರ್ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದವರಿಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಮತ್ತೆ ಪಂಪ್‌ಸೆಟ್ ಕೊಡುವುದಿಲ್ಲ; ಜಮೀನಿನ ನಿಯಮ ಪೂರೈಸಿದರೆ ಹೊಂಡವನ್ನು ಪರಿಗಣಿಸಬಹುದು.",
      ask_en="Can I get the pump set under Krishi Bhagya?", ask_kn="ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ನನಗೆ ಪಂಪ್‌ಸೆಟ್ ಸಿಗುತ್ತಾ?"),
]
D["raitha-siri"] = [
    T("v2rs-v1", V,
      "I grew {mil} on 1.5 hectares this season, and it is entered in the crop survey.",
      "ಈ ಹಂಗಾಮಿನಲ್ಲಿ 1.5 ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆದಿದ್ದೇನೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ.",
      "Your crop, {mil}, is one of the six eligible millets and is in the crop survey, so the 2024-25 rules would give Rs 10,000 per hectare (up to 2 hectares); but no Raitha Siri guidelines newer than 2024-25 are published, so confirm at the RSK that the incentive runs this year.",
      "ನೀವು ಬೆಳೆದ {mil_kn} ಆರು ಅರ್ಹ ಸಿರಿಧಾನ್ಯಗಳಲ್ಲಿ ಒಂದು ಮತ್ತು ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ, 2024-25 ರ ನಿಯಮದಂತೆ ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000 (2 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ) ಸಿಗುತ್ತಿತ್ತು; ಆದರೆ 2024-25 ರ ನಂತರದ ರೈತಸಿರಿ ಮಾರ್ಗಸೂಚಿ ಪ್ರಕಟವಾಗಿಲ್ಲ, ಈ ವರ್ಷ ಪ್ರೋತ್ಸಾಹಧನ ಇದೆಯೇ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಖಚಿತಪಡಿಸಿ.",
      fill=[m.MILLETS]),
    T("v2rs-n1", N,
      "This season I grew {bad} on 2 acres and recorded it in the crop survey.",
      "ಈ ಹಂಗಾಮಿನಲ್ಲಿ 2 ಎಕರೆಯಲ್ಲಿ {bad_kn} ಬೆಳೆದು ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಿಸಿದ್ದೇನೆ.",
      "The incentive (2024-25 guidelines) covers only six millets: barnyard, foxtail, kodo, browntop, little and proso; the {bad} you grew is not one of them, so it does not qualify.",
      "ಈ ಪ್ರೋತ್ಸಾಹಧನ (2024-25 ಮಾರ್ಗಸೂಚಿ) ಆರು ಸಿರಿಧಾನ್ಯಗಳಿಗೆ ಮಾತ್ರ: ಊದಲು, ನವಣೆ, ಹಾರಕ, ಕೊರಲೆ, ಸಾಮೆ, ಬರಗು; ನೀವು ಬೆಳೆದ {bad_kn} ಇದರಲ್ಲಿ ಇಲ್ಲದ ಕಾರಣ ಸಿಗುವುದಿಲ್ಲ.",
      fill=[NOT_SIX]),
]
PER_TEMPLATE = 8


def with_card(r):
    """Prompt = rule card(s) + question; keep the plain question for the leakage gate."""
    q = r.get("question") or r["prompt"]
    r["question"] = q
    r["prompt"], r["cards"] = rule_cards.grounded_user(q, CARDS, fallback=[r["scheme_id"]])
    return r


def main():
    v1 = [json.loads(l) for l in open(HERE / "train_v1.jsonl", encoding="utf-8")]
    seen = {r["prompt"] for r in v1}
    drills = []
    for sid, tpls in D.items():
        for tpl in tpls:
            for i in range(PER_TEMPLATE):
                lang = "kn" if i % 2 == 0 else "en"          # 50% Kannada (v1 Kannada reasons were weaker)
                for _ in range(50):
                    r = m.build(sid, tpl, lang)
                    if r["prompt"] not in seen:
                        break
                else:
                    raise RuntimeError(tpl["tid"])
                seen.add(r["prompt"]); r["source"] = "v2-drill"; drills.append(r)
    for i, r in enumerate(drills, 1):
        r["id"] = f"train2-{i:04d}"
    rows = [with_card(dict(r)) for r in v1] + [with_card(r) for r in drills]
    with open(HERE / "train_v2.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(HERE / "train_v2.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["prompt", "completion"])
        for r in rows:
            w.writerow([r["prompt"], r["completion"]])
    print("rows:", len(rows), "| v1:", len(v1), "| drills:", len(drills), "| templates:", sum(len(t) for t in D.values()))
    print("status:", dict(Counter(r["status"] for r in rows)), "| lang:", dict(Counter(r["lang"] for r in rows)))
    print("cards per prompt:", dict(Counter(len(r["cards"]) for r in rows)))
    print("card != scheme:", sum(1 for r in rows if r["scheme_id"] not in r["cards"]))
    L = sorted(len(r["prompt"]) for r in rows); print("prompt chars median/max:", L[len(L) // 2], L[-1])


if __name__ == "__main__":
    main()
