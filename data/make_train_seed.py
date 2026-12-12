"""
Raitha Scheme Navigator - TRAINING SEED generator (Phase 2, step 2.1).

Builds ~640 farmer questions + answers in the locked bilingual format, grounded ONLY in
../sources/*.md. This is the seed that Adaption will later rephrase / expand.

Separation from the held-out gold test set (../gold/gold_test.jsonl):
  * every scenario template here is NEW (different situations, wording and numbers);
  * different farmer names, different districts, different intros and question endings;
  * the only thing shared with make_gold.py is the per-scheme constants
    (official scheme name, documents list, where to apply, note), which are facts, not test items;
  * check_overlap.py measures similarity to every gold question and fails on near-duplicates.

Run:  python make_train_seed.py
Out:  train_seed.jsonl   full records
      train_seed.csv     prompt / completion (+ metadata) for upload to Adaption
"""
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "gold"))
from make_gold import SCHEMES as GOLD_SCHEMES, STATUS_KN, ORDER  # scheme constants only

SEED = 20261209
rng = random.Random(SEED)
E, N, V = "ELIGIBLE", "NOT ELIGIBLE", "NEEDS VERIFICATION"

# ------------------------------------------------------------------ fillers (disjoint from gold)
NAMES = [("Chandrashekar", "ಚಂದ್ರಶೇಖರ್"), ("Parvathamma", "ಪಾರ್ವತಮ್ಮ"), ("Veeresh", "ವೀರೇಶ್"),
         ("Sharanappa", "ಶರಣಪ್ಪ"), ("Bhagya", "ಭಾಗ್ಯ"), ("Girish", "ಗಿರೀಶ್"),
         ("Neelamma", "ನೀಲಮ್ಮ"), ("Anand", "ಆನಂದ್"), ("Sumitra", "ಸುಮಿತ್ರಾ"),
         ("Rudrappa", "ರುದ್ರಪ್ಪ"), ("Jayamma", "ಜಯಮ್ಮ"), ("Mahesh", "ಮಹೇಶ್"),
         ("Padma", "ಪದ್ಮಾ"), ("Thimmappa", "ತಿಮ್ಮಪ್ಪ"), ("Roopa", "ರೂಪಾ"), ("Eranna", "ಈರಣ್ಣ")]
DISTS = [("Shivamogga", "ಶಿವಮೊಗ್ಗ"), ("Chikkamagaluru", "ಚಿಕ್ಕಮಗಳೂರು"), ("Ballari", "ಬಳ್ಳಾರಿ"),
         ("Vijayanagara", "ವಿಜಯನಗರ"), ("Yadgir", "ಯಾದಗಿರಿ"), ("Bagalkot", "ಬಾಗಲಕೋಟೆ"),
         ("Dharwad", "ಧಾರವಾಡ"), ("Chamarajanagar", "ಚಾಮರಾಜನಗರ"), ("Ramanagara", "ರಾಮನಗರ"),
         ("Bengaluru Rural", "ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ"), ("Kodagu", "ಕೊಡಗು"), ("Udupi", "ಉಡುಪಿ"),
         ("Dakshina Kannada", "ದಕ್ಷಿಣ ಕನ್ನಡ"), ("Uttara Kannada", "ಉತ್ತರ ಕನ್ನಡ")]

# (text, has_name, has_age)
INTRO_EN = [("Namaskara, this is {name} from a village in {dist} district, {age} years old.", 1, 1),
            ("{name}, {age}, farming in {dist}.", 1, 1),
            ("Hello sir, I am calling from {dist}; my age is {age}.", 0, 1),
            ("I farm in {dist} district.", 0, 0),
            ("Sir, I have a doubt.", 0, 0),
            ("", 0, 0)]
INTRO_KN = [("ನಮಸ್ಕಾರ ಸರ್, ನಾನು {dist_kn} ಜಿಲ್ಲೆಯ ಒಂದು ಹಳ್ಳಿಯಿಂದ {name_kn}, ನನಗೆ {age} ವರ್ಷ.", 1, 1),
            ("{name_kn}, {age} ವರ್ಷ, {dist_kn} ಜಿಲ್ಲೆ.", 1, 1),
            ("ಸರ್, {dist_kn} ಕಡೆಯಿಂದ ಮಾತಾಡುತ್ತಿದ್ದೇನೆ, ನನ್ನ ವಯಸ್ಸು {age}.", 0, 1),
            ("ನಾನು {dist_kn} ಜಿಲ್ಲೆಯಲ್ಲಿ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ.", 0, 0),
            ("ಸರ್, ಒಂದು ಸಂದೇಹ ಇದೆ.", 0, 0),
            ("", 0, 0)]
PLAIN = (4, 5)  # intro indices with no name / district / farming claim

ASK_EN = ["Do I qualify for {s}?", "Is {s} available for someone like me?",
          "Can you check whether {s} applies to me?", "What is my eligibility under {s}?",
          "Will {s} be given to me?"]
ASK_KN = ["{s} ನನಗೆ ಅನ್ವಯವಾಗುತ್ತಾ?", "{s} ಸಿಗುವ ಸಾಧ್ಯತೆ ನನಗೆ ಇದೆಯಾ?",
          "{s} ಅಡಿ ನನಗೆ ಅವಕಾಶ ಇದೆಯೇ?", "ನನಗೆ {s} ಪಡೆಯುವ ಅರ್ಹತೆ ಇದೆಯಾ, ತಿಳಿಸಿ.",
          "{s} ಬಗ್ಗೆ ನನ್ನ ಅರ್ಹತೆ ಏನು?"]

ALIAS = {
    "pm-kisan": (["PM-KISAN", "PM Kisan Samman Nidhi", "the Rs 6,000 PM-KISAN payment"],
                 ["ಪಿಎಂ-ಕಿಸಾನ್", "ಪಿಎಂ ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ", "ವರ್ಷಕ್ಕೆ 6000 ರೂಪಾಯಿಯ ಪಿಎಂ-ಕಿಸಾನ್"]),
    "pmfby": (["PMFBY", "the Fasal Bima crop insurance", "PM Fasal Bima Yojana"],
              ["ಫಸಲ್ ಬಿಮಾ", "ಬೆಳೆ ವಿಮೆ (ಫಸಲ್ ಬಿಮಾ)", "ಪ್ರಧಾನಮಂತ್ರಿ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆ"]),
    "kcc": (["a Kisan Credit Card", "KCC", "the KCC loan"],
            ["ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್", "KCC", "KCC ಸಾಲ"]),
    "shc": (["the Soil Health Card scheme", "a free Soil Health Card", "soil testing under the Soil Health Card"],
            ["ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ", "ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್", "ಉಚಿತ ಮಣ್ಣು ಪರೀಕ್ಷೆ"]),
    "pmksy-pdmc": (["Per Drop More Crop", "the PMKSY micro-irrigation subsidy", "the drip/sprinkler subsidy"],
                   ["ಪ್ರತಿ ಹನಿಗೆ ಹೆಚ್ಚು ಬೆಳೆ ಯೋಜನೆ", "ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ ಸಹಾಯಧನ", "ಹನಿ/ತುಂತುರು ನೀರಾವರಿ ಸಹಾಯಧನ"]),
    "pm-kusum": (["PM-KUSUM", "the PM-KUSUM solar scheme", "the solar pump subsidy (PM-KUSUM)"],
                 ["ಪಿಎಂ-ಕುಸುಮ್", "ಪಿಎಂ-ಕುಸುಮ್ ಸೋಲಾರ್ ಯೋಜನೆ", "ಸೋಲಾರ್ ಪಂಪ್ ಸಹಾಯಧನ (ಪಿಎಂ-ಕುಸುಮ್)"]),
    "krishi-bhagya": (["Krishi Bhagya", "the Krishi Bhagya farm pond scheme", "Krishi Bhagya Yojane"],
                      ["ಕೃಷಿ ಭಾಗ್ಯ", "ಕೃಷಿ ಭಾಗ್ಯ ಯೋಜನೆ", "ಕೃಷಿ ಹೊಂಡದ ಕೃಷಿ ಭಾಗ್ಯ ಯೋಜನೆ"]),
    "raitha-siri": (["Raitha Siri", "the Raitha Siri millet incentive", "the Raitha Siri scheme"],
                    ["ರೈತಸಿರಿ", "ರೈತಸಿರಿ ಪ್ರೋತ್ಸಾಹಧನ", "ರೈತಸಿರಿ ಯೋಜನೆ"]),
}


def ch(key, vals):
    return [{key: v} for v in vals]


def T(tid, status, en, kn, ren, rkn, fill=(), ask_en=None, ask_kn=None, intro="any"):
    """intro: 'any' | 'age' (intro must state the age) | 'plain' (no name/district/farming claim)."""
    return dict(tid=tid, status=status, en=en, kn=kn, ren=ren, rkn=rkn, fill=list(fill),
                ask_en=ask_en, ask_kn=ask_kn, intro=intro)


ACRES = ch("a", [1.25, 1.75, 2.25, 2.75, 3.5, 4.5, 6])
CROPS = [{"crop": c, "crop_kn": k, "season": s, "season_kn": sk} for c, k, s, sk in
         [("groundnut", "ಶೇಂಗಾ", "Kharif", "ಮುಂಗಾರು"), ("green gram", "ಹೆಸರು", "Kharif", "ಮುಂಗಾರು"),
          ("ragi", "ರಾಗಿ", "Kharif", "ಮುಂಗಾರು"), ("sunflower", "ಸೂರ್ಯಕಾಂತಿ", "Rabi", "ಹಿಂಗಾರು"),
          ("wheat", "ಗೋಧಿ", "Rabi", "ಹಿಂಗಾರು"), ("safflower", "ಕುಸುಬೆ", "Rabi", "ಹಿಂಗಾರು")]]
HORTI = [{"hc": c, "hc_kn": k} for c, k in
         [("mango", "ಮಾವು"), ("grapes", "ದ್ರಾಕ್ಷಿ"), ("papaya", "ಪಪ್ಪಾಯಿ"),
          ("turmeric", "ಅರಿಶಿನ"), ("guava", "ಸೀಬೆ")]]
MILLETS = [{"mil": m, "mil_kn": k} for m, k in
           [("foxtail millet (navane)", "ನವಣೆ"), ("little millet (saame)", "ಸಾಮೆ"),
            ("kodo millet (haraka)", "ಹಾರಕ"), ("browntop millet (korale)", "ಕೊರಲೆ"),
            ("proso millet (baragu)", "ಬರಗು"), ("barnyard millet (oodalu)", "ಊದಲು")]]
CATS = [{"cat": "Scheduled Caste", "cat_kn": "ಪರಿಶಿಷ್ಟ ಜಾತಿ"},
        {"cat": "Scheduled Tribe", "cat_kn": "ಪರಿಶಿಷ್ಟ ಪಂಗಡ"}]
WORK_AGE = ch("age", [23, 29, 34, 41, 47, 53, 58])

TPL = {}

# ================================================================== 01 PM-KISAN
TPL["pm-kisan"] = dict(counts={E: 34, N: 44, V: 16}, templates=[
    T("tpk-e1", E,
      "The {a} acres we cultivate are registered in my own name in the RTC. My spouse works as a daily-wage labourer and nobody in our home has ever paid income tax.",
      "ನಾವು ಸಾಗುವಳಿ ಮಾಡುವ {a} ಎಕರೆ ಜಮೀನು ಪಹಣಿಯಲ್ಲಿ ನನ್ನ ಹೆಸರಿನಲ್ಲೇ ಇದೆ. ನನ್ನ ಮನೆಯವರು ದಿನಗೂಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾರೆ, ನಮ್ಮ ಮನೆಯಲ್ಲಿ ಯಾರೂ ಎಂದೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿಲ್ಲ.",
      "PM-KISAN is for every landholding farmer family with cultivable land in their name; daily-wage work is not an exclusion and no one in your family pays income tax.",
      "ತಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಸಾಗುವಳಿ ಜಮೀನು ಇರುವ ಪ್ರತಿಯೊಂದು ರೈತ ಕುಟುಂಬಕ್ಕೂ ಪಿಎಂ-ಕಿಸಾನ್ ಅನ್ವಯಿಸುತ್ತದೆ; ದಿನಗೂಲಿ ಕೆಲಸ ಹೊರಗಿಡುವ ಕಾರಣವಲ್ಲ, ನಿಮ್ಮ ಕುಟುಂಬದಲ್ಲಿ ಯಾರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
      [ACRES]),
    T("tpk-e2", E,
      "My land is {ha} hectares in my name, more than most people in our village. We have no government job and no income tax. Someone told me there is a 2-hectare limit.",
      "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {ha} ಹೆಕ್ಟೇರ್ ಜಮೀನು ಇದೆ, ನಮ್ಮ ಹಳ್ಳಿಯ ಹೆಚ್ಚಿನವರಿಗಿಂತ ಜಾಸ್ತಿ. ಸರ್ಕಾರಿ ನೌಕರಿ ಇಲ್ಲ, ಆದಾಯ ತೆರಿಗೆಯೂ ಇಲ್ಲ. 2 ಹೆಕ್ಟೇರ್ ಮಿತಿ ಇದೆ ಎಂದು ಯಾರೋ ಹೇಳಿದರು.",
      "There is no land-size limit: farmer families owning more than 2 hectares are also covered, and none of the exclusions apply to you.",
      "ಜಮೀನಿನ ಗಾತ್ರಕ್ಕೆ ಮಿತಿ ಇಲ್ಲ: 2 ಹೆಕ್ಟೇರ್‌ಗಿಂತ ಹೆಚ್ಚು ಜಮೀನು ಇರುವ ರೈತ ಕುಟುಂಬಗಳಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ, ನಿಮಗೆ ಯಾವುದೇ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ.",
      [ch("ha", [2.5, 3, 4, 5.5])]),
    T("tpk-e3", E,
      "The {a} acres are in my name. Besides farming, I drive a goods vehicle for a private transporter. My earnings are small and I have never paid income tax.",
      "{a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ. ಕೃಷಿಯ ಜೊತೆಗೆ ಖಾಸಗಿ ಸಾರಿಗೆಯವರ ಸರಕು ವಾಹನ ಓಡಿಸುತ್ತೇನೆ. ಸಂಪಾದನೆ ಕಡಿಮೆ, ಎಂದೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿಲ್ಲ.",
      "A private job is not an exclusion; you hold land in your name and have not paid income tax, so you qualify.",
      "ಖಾಸಗಿ ಕೆಲಸ ಹೊರಗಿಡುವ ಕಾರಣವಲ್ಲ; ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಜಮೀನು ಇದೆ ಮತ್ತು ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿಲ್ಲ, ಆದ್ದರಿಂದ ನೀವು ಅರ್ಹರು.",
      [ACRES]),
    T("tpk-e4", E,
      "I retired as a Class IV helper from KSRTC (a state transport corporation) and own {a} acres in my name. I do not pay income tax.",
      "ನಾನು KSRTC (ರಾಜ್ಯ ಸಾರಿಗೆ ನಿಗಮ) ಯಲ್ಲಿ ವರ್ಗ-4 ಸಹಾಯಕ ಹುದ್ದೆಯಿಂದ ನಿವೃತ್ತಿ ಹೊಂದಿದ್ದೇನೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
      "Employees of State PSEs are excluded, but Class IV / Group D / MTS staff are specifically left out of that exclusion, so you remain eligible.",
      "ರಾಜ್ಯ ಸಾರ್ವಜನಿಕ ಉದ್ದಿಮೆಗಳ ನೌಕರರು ಅರ್ಹರಲ್ಲ, ಆದರೆ ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ / ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿಗೆ ಈ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ, ಆದ್ದರಿಂದ ನೀವು ಅರ್ಹರು.",
      [ACRES, ch("age", [60, 63, 67])]),
    T("tpk-e5", E,
      "I completed a diploma in civil engineering but never registered or practised as an engineer. I only cultivate my {a} acres, which are in my name, and I don't pay income tax.",
      "ನಾನು ಸಿವಿಲ್ ಎಂಜಿನಿಯರಿಂಗ್ ಡಿಪ್ಲೊಮಾ ಮುಗಿಸಿದ್ದೇನೆ, ಆದರೆ ಎಂಜಿನಿಯರ್ ಆಗಿ ನೋಂದಣಿ ಮಾಡಿಲ್ಲ, ವೃತ್ತಿಯನ್ನೂ ಮಾಡಿಲ್ಲ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿರುವ {a} ಎಕರೆಯಲ್ಲಿ ಕೃಷಿ ಮಾತ್ರ ಮಾಡುತ್ತೇನೆ, ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
      "The professional exclusion applies only to engineers, doctors, lawyers, CAs and architects who are registered with a professional body and practising; a qualification alone does not disqualify you.",
      "ವೃತ್ತಿಪರ ಸಂಸ್ಥೆಯಲ್ಲಿ ನೋಂದಾಯಿಸಿ ವೃತ್ತಿ ನಡೆಸುತ್ತಿರುವ ಎಂಜಿನಿಯರ್, ವೈದ್ಯ, ವಕೀಲ, CA ಮತ್ತು ವಾಸ್ತುಶಿಲ್ಪಿಗಳಿಗೆ ಮಾತ್ರ ಹೊರಗಿಡುವ ನಿಯಮ; ಕೇವಲ ವಿದ್ಯಾರ್ಹತೆ ಇದ್ದರೆ ಅನರ್ಹರಾಗುವುದಿಲ್ಲ.",
      [ACRES]),
    T("tpk-n1", N,
      "I have {a} acres in my name. My spouse works in a private bank and income tax was paid on that salary last year.",
      "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಮನೆಯವರು ಖಾಸಗಿ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾರೆ, ಕಳೆದ ವರ್ಷ ಆ ಸಂಬಳದ ಮೇಲೆ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಲಾಗಿದೆ.",
      "If any member of the family, including the spouse, paid income tax in the last assessment year, the whole family is excluded.",
      "ಕಳೆದ ಮೌಲ್ಯಮಾಪನ ವರ್ಷದಲ್ಲಿ ಕುಟುಂಬದ ಯಾರಾದರೂ (ಪತಿ/ಪತ್ನಿ ಸೇರಿ) ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿದ್ದರೆ ಇಡೀ ಕುಟುಂಬ ಅರ್ಹವಲ್ಲ.",
      [ACRES]),
    T("tpk-n2", N,
      "I work as a Village Accountant (Group C) in the revenue department and also own {a} acres of farmland.",
      "ನಾನು ಕಂದಾಯ ಇಲಾಖೆಯಲ್ಲಿ ಗ್ರಾಮ ಲೆಕ್ಕಾಧಿಕಾರಿ (ಗ್ರೂಪ್ ಸಿ) ಆಗಿ ಕೆಲಸ ಮಾಡುತ್ತೇನೆ, {a} ಎಕರೆ ಕೃಷಿ ಜಮೀನೂ ಇದೆ.",
      "Serving State Government employees are excluded unless they are MTS / Class IV / Group D; a Group C post is not exempt.",
      "ಸೇವೆಯಲ್ಲಿರುವ ರಾಜ್ಯ ಸರ್ಕಾರಿ ನೌಕರರು ಅರ್ಹರಲ್ಲ, ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ; ಗ್ರೂಪ್ ಸಿ ಹುದ್ದೆಗೆ ವಿನಾಯಿತಿ ಇಲ್ಲ.",
      [ACRES]),
    T("tpk-n3", N,
      "I am a junior engineer at {pse}, a state government company, and I own {a} acres that my family cultivates.",
      "ನಾನು ರಾಜ್ಯ ಸರ್ಕಾರಿ ಕಂಪನಿಯಾದ {pse_kn} ನಲ್ಲಿ ಕಿರಿಯ ಎಂಜಿನಿಯರ್ ಆಗಿದ್ದೇನೆ, ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಕುಟುಂಬ ಕೃಷಿ ಮಾಡುತ್ತದೆ.",
      "Officers and employees of State Public Sector Enterprises are excluded; only MTS / Class IV / Group D staff are exempt.",
      "ರಾಜ್ಯ ಸಾರ್ವಜನಿಕ ವಲಯದ ಉದ್ದಿಮೆಗಳ ಅಧಿಕಾರಿಗಳು ಮತ್ತು ನೌಕರರು ಅರ್ಹರಲ್ಲ; ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಮಾತ್ರ ವಿನಾಯಿತಿ.",
      [ACRES, [{"pse": "BESCOM", "pse_kn": "ಬೆಸ್ಕಾಂ"}, {"pse": "HESCOM", "pse_kn": "ಹೆಸ್ಕಾಂ"},
               {"pse": "KPTCL", "pse_kn": "ಕೆಪಿಟಿಸಿಎಲ್"}]]),
    T("tpk-n4", N,
      "I work as a {prof}, registered with the {body}, and run my own practice in the taluk town. I also own {a} acres.",
      "ನಾನು {body_kn} ನಲ್ಲಿ ನೋಂದಾಯಿತ {prof_kn}, ತಾಲ್ಲೂಕು ಕೇಂದ್ರದಲ್ಲಿ ಸ್ವಂತ ಕಚೇರಿ ನಡೆಸುತ್ತೇನೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆಯೂ ಇದೆ.",
      "Registered professionals who practise (doctors, engineers, lawyers, CAs, architects) are excluded from PM-KISAN even if they own farmland.",
      "ನೋಂದಣಿಯಾಗಿ ವೃತ್ತಿ ನಡೆಸುತ್ತಿರುವ ವೃತ್ತಿಪರರು (ವೈದ್ಯರು, ಎಂಜಿನಿಯರ್‌ಗಳು, ವಕೀಲರು, CA, ವಾಸ್ತುಶಿಲ್ಪಿಗಳು) ಕೃಷಿ ಜಮೀನು ಇದ್ದರೂ ಪಿಎಂ-ಕಿಸಾನ್‌ಗೆ ಅರ್ಹರಲ್ಲ.",
      [ACRES, [{"prof": "architect", "body": "Council of Architecture", "prof_kn": "ವಾಸ್ತುಶಿಲ್ಪಿ", "body_kn": "ವಾಸ್ತುಶಿಲ್ಪ ಪರಿಷತ್ತು (Council of Architecture)"},
               {"prof": "dentist", "body": "Dental Council", "prof_kn": "ದಂತ ವೈದ್ಯ", "body_kn": "ದಂತ ವೈದ್ಯಕೀಯ ಪರಿಷತ್ತು"},
               {"prof": "civil engineer", "body": "Institution of Engineers", "prof_kn": "ಸಿವಿಲ್ ಎಂಜಿನಿಯರ್", "body_kn": "ಇನ್‌ಸ್ಟಿಟ್ಯೂಷನ್ ಆಫ್ ಎಂಜಿನಿಯರ್ಸ್"}]]),
    T("tpk-n5", N,
      "My spouse {pol}. The {a} acres are in my name.",
      "ನನ್ನ ಮನೆಯವರು {pol_kn}. {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ.",
      "Families with a present or former MP, MLA, MLC, minister, mayor of a municipal corporation or District Panchayat chairperson are excluded.",
      "ಹಾಲಿ ಅಥವಾ ಮಾಜಿ ಸಂಸದರು, ಶಾಸಕರು, ವಿಧಾನ ಪರಿಷತ್ ಸದಸ್ಯರು, ಸಚಿವರು, ಮಹಾನಗರ ಪಾಲಿಕೆ ಮೇಯರ್ ಅಥವಾ ಜಿಲ್ಲಾ ಪಂಚಾಯಿತಿ ಅಧ್ಯಕ್ಷರು ಇರುವ ಕುಟುಂಬಗಳು ಅರ್ಹವಲ್ಲ.",
      [ACRES, [{"pol": "was the mayor of the Hubballi-Dharwad Municipal Corporation", "pol_kn": "ಹುಬ್ಬಳ್ಳಿ-ಧಾರವಾಡ ಮಹಾನಗರ ಪಾಲಿಕೆಯ ಮೇಯರ್ ಆಗಿದ್ದರು"},
               {"pol": "is a sitting Member of the Legislative Council (MLC)", "pol_kn": "ಈಗ ವಿಧಾನ ಪರಿಷತ್ ಸದಸ್ಯರಾಗಿದ್ದಾರೆ"},
               {"pol": "served as a Rajya Sabha member", "pol_kn": "ರಾಜ್ಯಸಭಾ ಸದಸ್ಯರಾಗಿದ್ದರು"}]]),
    T("tpk-n6", N,
      "The {a} acres I look after belong to our {inst}, not to me personally.",
      "ನಾನು ನೋಡಿಕೊಳ್ಳುವ {a} ಎಕರೆ ಜಮೀನು ನಮ್ಮ {inst_kn} ಹೆಸರಿನಲ್ಲಿದೆ, ನನ್ನ ವೈಯಕ್ತಿಕ ಹೆಸರಿನಲ್ಲಿ ಅಲ್ಲ.",
      "Institutional landholders such as cooperatives, companies and societies are excluded, and the land is not in your own name.",
      "ಸಹಕಾರ ಸಂಘ, ಕಂಪನಿ, ಸಂಸ್ಥೆಗಳಂತಹ ಸಾಂಸ್ಥಿಕ ಭೂಹಿಡುವಳಿದಾರರು ಅರ್ಹರಲ್ಲ, ಮತ್ತು ಜಮೀನು ನಿಮ್ಮ ಸ್ವಂತ ಹೆಸರಿನಲ್ಲೂ ಇಲ್ಲ.",
      [ch("a", [7, 12, 18]), [{"inst": "village milk cooperative society", "inst_kn": "ಹಾಲು ಉತ್ಪಾದಕರ ಸಹಕಾರ ಸಂಘದ"},
                              {"inst": "family's private limited company", "inst_kn": "ಕುಟುಂಬದ ಖಾಸಗಿ ಲಿಮಿಟೆಡ್ ಕಂಪನಿಯ"},
                              {"inst": "school's education society", "inst_kn": "ಶಾಲೆಯ ಶಿಕ್ಷಣ ಸಂಸ್ಥೆಯ"}]],
      ask_en="Can PM-KISAN be paid for this land?", ask_kn="ಈ ಜಮೀನಿಗೆ ಪಿಎಂ-ಕಿಸಾನ್ ಹಣ ಸಿಗುತ್ತದೆಯೇ?"),
    T("tpk-n7", N,
      "I work as a farm labourer on other people's fields. I have no land of my own.",
      "ನಾನು ಬೇರೆಯವರ ಹೊಲಗಳಲ್ಲಿ ಕೂಲಿ ಕೆಲಸ ಮಾಡುತ್ತೇನೆ. ನನಗೆ ಸ್ವಂತ ಜಮೀನು ಇಲ್ಲ.",
      "PM-KISAN is only for families with cultivable land in their own names; agricultural labourers without land are not covered.",
      "ಸ್ವಂತ ಹೆಸರಿನಲ್ಲಿ ಸಾಗುವಳಿ ಜಮೀನು ಇರುವ ಕುಟುಂಬಗಳಿಗೆ ಮಾತ್ರ ಪಿಎಂ-ಕಿಸಾನ್; ಜಮೀನು ಇಲ್ಲದ ಕೃಷಿ ಕೂಲಿಕಾರರು ಒಳಪಡುವುದಿಲ್ಲ.",
      []),
    T("tpk-n8", N,
      "I retired as a depot manager from KSRTC and own {a} acres. My pension is Rs {p} a month.",
      "ನಾನು KSRTC ಯಲ್ಲಿ ಡಿಪೋ ವ್ಯವಸ್ಥಾಪಕ ಹುದ್ದೆಯಿಂದ ನಿವೃತ್ತಿ ಹೊಂದಿದ್ದೇನೆ, {a} ಎಕರೆ ಇದೆ. ತಿಂಗಳಿಗೆ ರೂ.{p} ಪಿಂಚಣಿ ಬರುತ್ತದೆ.",
      "Retired officers of State PSEs are excluded, and a monthly pension of Rs 10,000 or more (outside MTS / Class IV / Group D) also excludes the family.",
      "ರಾಜ್ಯ ಸಾರ್ವಜನಿಕ ಉದ್ದಿಮೆಗಳ ನಿವೃತ್ತ ಅಧಿಕಾರಿಗಳು ಅರ್ಹರಲ್ಲ; ತಿಂಗಳಿಗೆ ರೂ.10,000 ಅಥವಾ ಹೆಚ್ಚು ಪಿಂಚಣಿ (ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ) ಇದ್ದರೂ ಕುಟುಂಬ ಅರ್ಹವಲ್ಲ.",
      [ACRES, ch("p", [15000, 21000, 28000]), ch("age", [61, 65, 69])]),
    T("tpk-n9", N,
      "I am a regular (permanent) Group C clerk at our town municipal council. I also have {a} acres in my name.",
      "ನಾನು ನಮ್ಮ ಪುರಸಭೆಯಲ್ಲಿ ಕಾಯಂ ಗ್ರೂಪ್ ಸಿ ಗುಮಾಸ್ತ ಹುದ್ದೆಯಲ್ಲಿದ್ದೇನೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆಯೂ ಇದೆ.",
      "Regular employees of local bodies such as municipal councils are excluded, except MTS / Class IV / Group D staff.",
      "ಪುರಸಭೆಯಂತಹ ಸ್ಥಳೀಯ ಸಂಸ್ಥೆಗಳ ಕಾಯಂ ನೌಕರರು ಅರ್ಹರಲ್ಲ, ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ.",
      [ACRES]),
    T("tpk-v1", V,
      "I bought {a} acres last month. The sale deed is registered, but the RTC still shows the seller's name.",
      "ಕಳೆದ ತಿಂಗಳು {a} ಎಕರೆ ಜಮೀನು ಖರೀದಿಸಿದೆ. ಕ್ರಯಪತ್ರ ನೋಂದಣಿ ಆಗಿದೆ, ಆದರೆ ಪಹಣಿಯಲ್ಲಿ ಇನ್ನೂ ಮಾರಾಟಗಾರರ ಹೆಸರೇ ಇದೆ.",
      "The benefit needs land recorded in your name; until the RTC is updated after the purchase, your eligibility must be verified.",
      "ಲಾಭಕ್ಕೆ ಜಮೀನು ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ದಾಖಲಾಗಿರಬೇಕು; ಖರೀದಿಯ ನಂತರ ಪಹಣಿ ಬದಲಾಗುವವರೆಗೆ ನಿಮ್ಮ ಅರ್ಹತೆಯನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
      [ACRES]),
    T("tpk-v2", V,
      "My {a} acres are in my name. My spouse works as an outsourced data entry operator at the taluk hospital through a private agency.",
      "ನನ್ನ {a} ಎಕರೆ ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ. ನನ್ನ ಮನೆಯವರು ಖಾಸಗಿ ಏಜೆನ್ಸಿ ಮೂಲಕ ತಾಲ್ಲೂಕು ಆಸ್ಪತ್ರೆಯಲ್ಲಿ ಹೊರಗುತ್ತಿಗೆ ಡೇಟಾ ಎಂಟ್ರಿ ಆಪರೇಟರ್ ಆಗಿ ಕೆಲಸ ಮಾಡುತ್ತಾರೆ.",
      "The exclusion covers regular government employees; whether an outsourced agency worker counts must be confirmed, along with whether anyone paid income tax.",
      "ಹೊರಗಿಡುವ ನಿಯಮ ಕಾಯಂ ಸರ್ಕಾರಿ ನೌಕರರಿಗೆ; ಹೊರಗುತ್ತಿಗೆ ಏಜೆನ್ಸಿ ನೌಕರರಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆಯೇ ಮತ್ತು ಯಾರಾದರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿದ್ದಾರೆಯೇ ಎಂದು ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES]),
    T("tpk-v3", V,
      "I used to practise as a private doctor and stopped {y} years ago, but my name is still on the medical council register. I own {a} acres.",
      "ನಾನು ಖಾಸಗಿಯಾಗಿ ವೈದ್ಯ ವೃತ್ತಿ ಮಾಡುತ್ತಿದ್ದೆ, {y} ವರ್ಷಗಳ ಹಿಂದೆ ನಿಲ್ಲಿಸಿದ್ದೇನೆ, ಆದರೆ ವೈದ್ಯಕೀಯ ಪರಿಷತ್ತಿನ ನೋಂದಣಿಯಲ್ಲಿ ಇನ್ನೂ ನನ್ನ ಹೆಸರಿದೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ.",
      "Professionals are excluded when they are registered and still practising; since you stopped practising, this and your income-tax status must be confirmed.",
      "ನೋಂದಣಿಯಾಗಿ ಇನ್ನೂ ವೃತ್ತಿ ನಡೆಸುತ್ತಿರುವ ವೃತ್ತಿಪರರು ಅರ್ಹರಲ್ಲ; ನೀವು ವೃತ್ತಿ ನಿಲ್ಲಿಸಿರುವುದರಿಂದ ಇದನ್ನು ಮತ್ತು ನಿಮ್ಮ ಆದಾಯ ತೆರಿಗೆ ಸ್ಥಿತಿಯನ್ನು ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES, ch("y", [3, 5, 8]), ch("age", [66, 70, 72])]),
    T("tpk-v4", V,
      "Our {a} acres are ancestral land in the joint names of my brothers and me. The partition has not been done yet.",
      "ನಮ್ಮ {a} ಎಕರೆ ಪಿತ್ರಾರ್ಜಿತ ಜಮೀನು ನನ್ನ ಮತ್ತು ನನ್ನ ಸಹೋದರರ ಜಂಟಿ ಹೆಸರಿನಲ್ಲಿದೆ. ಇನ್ನೂ ಭಾಗ ಆಗಿಲ್ಲ.",
      "Land must be held in your name; how joint, undivided land is treated for each family must be checked at the CSC or RSK.",
      "ಜಮೀನು ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿರಬೇಕು; ಭಾಗವಾಗದ ಜಂಟಿ ಜಮೀನಿಗೆ ಪ್ರತಿ ಕುಟುಂಬಕ್ಕೆ ಹೇಗೆ ಅನ್ವಯಿಸುತ್ತದೆ ಎಂದು CSC ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು.",
      [ch("a", [4, 6, 9])]),
])

# ================================================================== 02 PMFBY
TPL["pmfby"] = dict(counts={E: 32, N: 34, V: 18}, templates=[
    T("tfb-e1", E,
      "I don't have any bank loan. I am sowing {crop} on my own {a} acres this {season} season, it is a notified crop for our village, and the enrolment dates are still open. I want to enrol myself at the CSC.",
      "ನನಗೆ ಯಾವುದೇ ಬ್ಯಾಂಕ್ ಸಾಲ ಇಲ್ಲ. ಈ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ ನನ್ನ ಸ್ವಂತ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಬಿತ್ತುತ್ತಿದ್ದೇನೆ, ನಮ್ಮ ಹಳ್ಳಿಗೆ ಇದು ಅಧಿಸೂಚಿತ ಬೆಳೆ, ನೋಂದಣಿ ದಿನಾಂಕ ಇನ್ನೂ ಇದೆ. CSC ಯಲ್ಲಿ ನಾನೇ ನೋಂದಾಯಿಸಬೇಕು.",
      "Farmers without a loan can also enrol; you have land records, a notified crop in a notified area, and you are within the enrolment window.",
      "ಸಾಲ ಪಡೆಯದ ರೈತರೂ ನೋಂದಾಯಿಸಬಹುದು; ನಿಮಗೆ ಜಮೀನು ದಾಖಲೆ ಇದೆ, ಅಧಿಸೂಚಿತ ಪ್ರದೇಶದಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆ, ಮತ್ತು ನೋಂದಣಿ ಅವಧಿಯೊಳಗಿದ್ದೀರಿ.",
      [ACRES, CROPS]),
    T("tfb-e2", E,
      "I grow {hc} on my {a} acres. The RSK notice lists {hc} as a notified crop for our taluk this season and the last date is 10 days away.",
      "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {hc_kn} ಬೆಳೆಯುತ್ತೇನೆ. ಈ ಹಂಗಾಮಿಗೆ ನಮ್ಮ ತಾಲ್ಲೂಕಿನ ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳ ಪಟ್ಟಿಯಲ್ಲಿ {hc_kn} ಇದೆ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ಸೂಚನೆ ಹೇಳುತ್ತದೆ, ಕೊನೆಯ ದಿನಾಂಕಕ್ಕೆ ಇನ್ನೂ 10 ದಿನ ಇದೆ.",
      "Commercial and horticultural crops are covered when notified for your area; the farmer premium for such crops is at most 5%, and you are within the deadline.",
      "ಅಧಿಸೂಚಿತವಾಗಿದ್ದರೆ ವಾಣಿಜ್ಯ ಮತ್ತು ತೋಟಗಾರಿಕೆ ಬೆಳೆಗಳಿಗೂ ವಿಮೆ ಇದೆ; ಇಂತಹ ಬೆಳೆಗಳಿಗೆ ರೈತರ ಪ್ರೀಮಿಯಂ ಗರಿಷ್ಠ 5%, ಮತ್ತು ನೀವು ಕೊನೆಯ ದಿನಾಂಕದೊಳಗಿದ್ದೀರಿ.",
      [ACRES, [{"hc": "cotton", "hc_kn": "ಹತ್ತಿ"}, {"hc": "onion", "hc_kn": "ಈರುಳ್ಳಿ"}, {"hc": "dry chilli", "hc_kn": "ಒಣ ಮೆಣಸಿನಕಾಯಿ"}]]),
    T("tfb-e3", E,
      "I have a Land Possession Certificate for {a} acres instead of an RTC. I am growing {crop}, which is notified here, and enrolment is open.",
      "ನನ್ನ {a} ಎಕರೆಗೆ ಪಹಣಿ ಬದಲು ಭೂ ಸ್ವಾಧೀನ ಪ್ರಮಾಣಪತ್ರ (LPC) ಇದೆ. ಇಲ್ಲಿ ಅಧಿಸೂಚಿತವಾಗಿರುವ {crop_kn} ಬೆಳೆಯುತ್ತಿದ್ದೇನೆ, ನೋಂದಣಿ ನಡೆಯುತ್ತಿದೆ.",
      "A Land Possession Certificate is an accepted land document for PMFBY; with a notified crop and an open window, you can enrol.",
      "ಫಸಲ್ ಬಿಮಾಗೆ ಭೂ ಸ್ವಾಧೀನ ಪ್ರಮಾಣಪತ್ರ (LPC) ಮಾನ್ಯ ದಾಖಲೆ; ಅಧಿಸೂಚಿತ ಬೆಳೆ ಮತ್ತು ನೋಂದಣಿ ಅವಧಿ ಇರುವುದರಿಂದ ನೀವು ನೋಂದಾಯಿಸಬಹುದು.",
      [ACRES, CROPS]),
    T("tfb-e4", E,
      "I was insured under PMFBY last season. This {season} I am sowing {crop} again on my {a} acres; it is notified and the window has just opened.",
      "ಕಳೆದ ಹಂಗಾಮಿನಲ್ಲಿ ಫಸಲ್ ಬಿಮಾ ವಿಮೆ ಮಾಡಿಸಿದ್ದೆ. ಈ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ ಮತ್ತೆ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಬಿತ್ತುತ್ತಿದ್ದೇನೆ; ಇದು ಅಧಿಸೂಚಿತ ಬೆಳೆ, ನೋಂದಣಿ ಈಗಷ್ಟೇ ಆರಂಭವಾಗಿದೆ.",
      "You meet this season's conditions (notified crop, land records, open window); enrol for this season before its cut-off date.",
      "ಈ ಹಂಗಾಮಿನ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸುತ್ತೀರಿ (ಅಧಿಸೂಚಿತ ಬೆಳೆ, ಜಮೀನು ದಾಖಲೆ, ನೋಂದಣಿ ಅವಧಿ); ಈ ಹಂಗಾಮಿನ ಕೊನೆಯ ದಿನಾಂಕದೊಳಗೆ ನೋಂದಾಯಿಸಿ.",
      [ACRES, CROPS]),
    T("tfb-n1", N,
      "After harvest I stored my {crop} in our godown at home, and rainwater leaked in and spoiled it.",
      "ಕೊಯ್ಲಿನ ನಂತರ ನನ್ನ {crop_kn} ಅನ್ನು ಮನೆಯ ಗೋದಾಮಿನಲ್ಲಿ ಇಟ್ಟಿದ್ದೆ, ಮಳೆನೀರು ಸೋರಿ ಹಾಳಾಯಿತು.",
      "Post-harvest cover is only for crops lying in 'cut and spread' condition in the field, up to 14 days after harvest; produce stored in a godown is not covered.",
      "ಕೊಯ್ಲಿನ ನಂತರದ ವಿಮೆ ಹೊಲದಲ್ಲಿ ಕತ್ತರಿಸಿ ಹರಡಿದ ಸ್ಥಿತಿಯಲ್ಲಿರುವ ಬೆಳೆಗೆ ಮಾತ್ರ, ಕೊಯ್ಲಿನಿಂದ 14 ದಿನಗಳವರೆಗೆ; ಗೋದಾಮಿನಲ್ಲಿ ಇಟ್ಟ ಉತ್ಪನ್ನಕ್ಕೆ ವಿಮೆ ಇಲ್ಲ.",
      [CROPS], ask_en="Can I claim this under PMFBY?", ask_kn="ಇದಕ್ಕೆ ಫಸಲ್ ಬಿಮಾ ಪರಿಹಾರ ಸಿಗುತ್ತದೆಯೇ?"),
    T("tfb-n2", N,
      "I harvested {crop} on my {a} acres and left it spread in the field to dry. Unseasonal rain damaged it {d} days after harvest. I was insured.",
      "ನನ್ನ {a} ಎಕರೆಯ {crop_kn} ಕೊಯ್ಲು ಮಾಡಿ ಒಣಗಲು ಹೊಲದಲ್ಲೇ ಹರಡಿದ್ದೆ. ಕೊಯ್ಲಾದ {d} ದಿನಗಳ ನಂತರ ಅಕಾಲಿಕ ಮಳೆಯಿಂದ ಹಾಳಾಯಿತು. ವಿಮೆ ಮಾಡಿಸಿದ್ದೆ.",
      "Post-harvest losses are covered only up to 14 days from harvest; damage after {d} days is outside the cover.",
      "ಕೊಯ್ಲಿನ ನಂತರದ ನಷ್ಟಕ್ಕೆ ಕೊಯ್ಲಿನಿಂದ 14 ದಿನಗಳವರೆಗೆ ಮಾತ್ರ ವಿಮೆ; {d} ದಿನಗಳ ನಂತರದ ಹಾನಿ ವಿಮೆಯ ವ್ಯಾಪ್ತಿಯಲ್ಲಿಲ್ಲ.",
      [ACRES, CROPS, ch("d", [18, 21, 25])],
      ask_en="Will PMFBY pay for this loss?", ask_kn="ಈ ನಷ್ಟಕ್ಕೆ ಫಸಲ್ ಬಿಮಾ ಪರಿಹಾರ ಕೊಡುತ್ತದೆಯೇ?"),
    T("tfb-n3", N,
      "I am an agricultural labourer. I don't cultivate any land myself, but I want crop insurance in case the harvest fails in our village.",
      "ನಾನು ಕೃಷಿ ಕೂಲಿಕಾರ. ನಾನೇ ಯಾವ ಜಮೀನನ್ನೂ ಸಾಗುವಳಿ ಮಾಡುವುದಿಲ್ಲ, ಆದರೆ ನಮ್ಮ ಊರಲ್ಲಿ ಬೆಳೆ ಹಾಳಾದರೆ ಎಂದು ಬೆಳೆ ವಿಮೆ ಬೇಕು.",
      "You must be a cultivator or sharecropper with an insurable interest in the crop and a land record or tenancy agreement; a labourer who grows no crop cannot be insured.",
      "ಬೆಳೆಯ ಮೇಲೆ ವಿಮಾ ಹಿತಾಸಕ್ತಿ ಇರುವ ಸಾಗುವಳಿದಾರ ಅಥವಾ ಪಾಲು ಬೆಳೆಗಾರರಾಗಿರಬೇಕು ಮತ್ತು ಜಮೀನು ದಾಖಲೆ ಅಥವಾ ಗೇಣಿ ಒಪ್ಪಂದ ಇರಬೇಕು; ಬೆಳೆ ಬೆಳೆಯದ ಕೂಲಿಕಾರರಿಗೆ ವಿಮೆ ಸಾಧ್ಯವಿಲ್ಲ.",
      []),
    T("tfb-n4", N,
      "Rains have failed this {season} season and my {crop} on {a} acres is drying up. I never enrolled, and the cut-off date passed {w} weeks ago.",
      "ಈ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ ಮಳೆ ಕೈಕೊಟ್ಟಿದೆ, ನನ್ನ {a} ಎಕರೆಯ {crop_kn} ಒಣಗುತ್ತಿದೆ. ನಾನು ನೋಂದಣಿ ಮಾಡಿರಲಿಲ್ಲ, ಕೊನೆಯ ದಿನಾಂಕ ಮುಗಿದು {w} ವಾರ ಆಯಿತು.",
      "Enrolment closes on the notified cut-off date for each season; once it has passed, you cannot join for this season's crop.",
      "ಪ್ರತಿ ಹಂಗಾಮಿನ ಅಧಿಸೂಚಿತ ಕೊನೆಯ ದಿನಾಂಕದಂದು ನೋಂದಣಿ ಮುಕ್ತಾಯವಾಗುತ್ತದೆ; ಅದು ಮುಗಿದ ಮೇಲೆ ಈ ಹಂಗಾಮಿನ ಬೆಳೆಗೆ ಸೇರಲು ಸಾಧ್ಯವಿಲ್ಲ.",
      [ACRES, CROPS, ch("w", [2, 3, 5])],
      ask_en="Can I enrol in PMFBY now?", ask_kn="ಈಗ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆಗೆ ನೋಂದಾಯಿಸಬಹುದಾ?"),
    T("tfb-n5", N,
      "I own {a} acres and grow {crop}. I also want insurance for my {thing} under PMFBY.",
      "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, {crop_kn} ಬೆಳೆಯುತ್ತೇನೆ. ನನ್ನ {thing_kn} ವಿಮೆಯನ್ನೂ ಫಸಲ್ ಬಿಮಾದಲ್ಲಿ ಮಾಡಿಸಬೇಕು.",
      "PMFBY is a crop insurance scheme; it covers crop losses only, not machinery, animals or buildings.",
      "ಫಸಲ್ ಬಿಮಾ ಬೆಳೆ ವಿಮಾ ಯೋಜನೆ; ಬೆಳೆ ನಷ್ಟಕ್ಕೆ ಮಾತ್ರ ವಿಮೆ, ಯಂತ್ರ, ಜಾನುವಾರು ಅಥವಾ ಕಟ್ಟಡಗಳಿಗೆ ಅಲ್ಲ.",
      [ACRES, CROPS, [{"thing": "tractor", "thing_kn": "ಟ್ರ್ಯಾಕ್ಟರ್‌ನ"},
                      {"thing": "two milch buffaloes", "thing_kn": "ಎರಡು ಹಾಲಿನ ಎಮ್ಮೆಗಳ"},
                      {"thing": "farm house", "thing_kn": "ತೋಟದ ಮನೆಯ"}]],
      ask_en="Is that possible under PMFBY?", ask_kn="ಫಸಲ್ ಬಿಮಾದಲ್ಲಿ ಇದು ಸಾಧ್ಯವೇ?"),
    T("tfb-v1", V,
      "Because of late rains I could sow {crop} on my {a} acres only now. I don't know this season's cut-off date for enrolment.",
      "ಮಳೆ ತಡವಾದ್ದರಿಂದ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಈಗಷ್ಟೇ ಬಿತ್ತಲು ಸಾಧ್ಯವಾಯಿತು. ಈ ಹಂಗಾಮಿನ ನೋಂದಣಿ ಕೊನೆಯ ದಿನಾಂಕ ಗೊತ್ತಿಲ್ಲ.",
      "You can join only before the notified cut-off date and only if the crop is notified for your area; check both today with your bank, CSC or RSK.",
      "ಅಧಿಸೂಚಿತ ಕೊನೆಯ ದಿನಾಂಕದೊಳಗೆ ಮತ್ತು ನಿಮ್ಮ ಪ್ರದೇಶಕ್ಕೆ ಬೆಳೆ ಅಧಿಸೂಚಿತವಾಗಿದ್ದರೆ ಮಾತ್ರ ಸೇರಬಹುದು; ಇವೆರಡನ್ನೂ ಇಂದೇ ಬ್ಯಾಂಕ್, CSC ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
      [ACRES, CROPS]),
    T("tfb-v2", V,
      "I farm {a} acres that are still in my late father's name. My siblings and I have not made any written agreement about who cultivates it.",
      "ನಾನು ಕೃಷಿ ಮಾಡುವ {a} ಎಕರೆ ಇನ್ನೂ ದಿವಂಗತ ತಂದೆಯ ಹೆಸರಿನಲ್ಲಿದೆ. ಯಾರು ಸಾಗುವಳಿ ಮಾಡಬೇಕು ಎಂಬ ಬಗ್ಗೆ ನಾನು ಮತ್ತು ನನ್ನ ಒಡಹುಟ್ಟಿದವರು ಯಾವುದೇ ಲಿಖಿತ ಒಪ್ಪಂದ ಮಾಡಿಕೊಂಡಿಲ್ಲ.",
      "PMFBY needs a valid land record or tenancy agreement in your favour; with the land still in your late father's name, the bank or CSC must confirm which document they will accept.",
      "ಫಸಲ್ ಬಿಮಾಗೆ ನಿಮ್ಮ ಪರವಾಗಿ ಮಾನ್ಯ ಜಮೀನು ದಾಖಲೆ ಅಥವಾ ಗೇಣಿ ಒಪ್ಪಂದ ಬೇಕು; ಜಮೀನು ಇನ್ನೂ ತಂದೆಯ ಹೆಸರಿನಲ್ಲಿರುವುದರಿಂದ ಯಾವ ದಾಖಲೆ ಸ್ವೀಕರಿಸುತ್ತಾರೆ ಎಂದು ಬ್ಯಾಂಕ್ ಅಥವಾ CSC ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES]),
    T("tfb-v3", V,
      "A middleman took Rs {amt} from me saying he would enrol my {a} acres of {crop} in PMFBY, but I have no receipt or application number.",
      "ನನ್ನ {a} ಎಕರೆ {crop_kn} ಬೆಳೆಯನ್ನು ಫಸಲ್ ಬಿಮಾದಲ್ಲಿ ನೋಂದಾಯಿಸುತ್ತೇನೆ ಎಂದು ಒಬ್ಬ ಮಧ್ಯವರ್ತಿ ನನ್ನಿಂದ ರೂ.{amt} ತೆಗೆದುಕೊಂಡ, ಆದರೆ ನನ್ನ ಬಳಿ ರಸೀದಿ ಅಥವಾ ಅರ್ಜಿ ಸಂಖ್ಯೆ ಇಲ್ಲ.",
      "Without an application number or premium receipt your enrolment cannot be confirmed; check 'Application Status' on pmfby.gov.in or ask your bank / CSC before the cut-off.",
      "ಅರ್ಜಿ ಸಂಖ್ಯೆ ಅಥವಾ ಪ್ರೀಮಿಯಂ ರಸೀದಿ ಇಲ್ಲದೆ ನೋಂದಣಿಯನ್ನು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ; pmfby.gov.in ನಲ್ಲಿ 'Application Status' ನೋಡಿ ಅಥವಾ ಕೊನೆಯ ದಿನಾಂಕದೊಳಗೆ ಬ್ಯಾಂಕ್ / CSC ಯಲ್ಲಿ ವಿಚಾರಿಸಿ.",
      [ACRES, CROPS, ch("amt", [300, 500, 800])],
      ask_en="Am I insured or not?", ask_kn="ನನಗೆ ವಿಮೆ ಆಗಿದೆಯೋ ಇಲ್ಲವೋ?"),
])

# ================================================================== 03 KCC
TPL["kcc"] = dict(counts={E: 40, N: 22, V: 16}, templates=[
    T("tkc-e1", E,
      "I am a sharecropper. I give half the harvest to the landowner for the {a} acres I cultivate. I need money for inputs.",
      "ನಾನು ಪಾಲು ಬೆಳೆಗಾರ. ನಾನು ಕೃಷಿ ಮಾಡುವ {a} ಎಕರೆಯ ಅರ್ಧ ಫಸಲನ್ನು ಭೂಮಾಲೀಕರಿಗೆ ಕೊಡುತ್ತೇನೆ. ಬೀಜ-ಗೊಬ್ಬರಕ್ಕೆ ಹಣ ಬೇಕು.",
      "Sharecroppers, tenant farmers and oral lessees are all eligible for KCC, and your age is within 18 to 75.",
      "ಪಾಲು ಬೆಳೆಗಾರರು, ಗೇಣಿದಾರರು ಮತ್ತು ಬಾಯಿಮಾತಿನ ಗೇಣಿದಾರರು ಎಲ್ಲರೂ KCC ಗೆ ಅರ್ಹರು, ನಿಮ್ಮ ವಯಸ್ಸು 18 ರಿಂದ 75 ರ ಒಳಗಿದೆ.",
      [ACRES, WORK_AGE], intro="age"),
    T("tkc-e2", E,
      "My brother and I jointly own {a} acres and farm together. We want to apply for one Kisan Credit Card as joint borrowers.",
      "ನಾನು ಮತ್ತು ನನ್ನ ಸಹೋದರ ಜಂಟಿಯಾಗಿ {a} ಎಕರೆ ಹೊಂದಿದ್ದೇವೆ, ಒಟ್ಟಿಗೆ ಕೃಷಿ ಮಾಡುತ್ತೇವೆ. ಜಂಟಿ ಸಾಲಗಾರರಾಗಿ ಒಂದು ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್‌ಗೆ ಅರ್ಜಿ ಹಾಕಬೇಕು.",
      "KCC is available to owner cultivators as individual or joint borrowers, within the 18 to 75 age range.",
      "ಸ್ವಂತ ಜಮೀನಿನ ರೈತರು ವೈಯಕ್ತಿಕವಾಗಿ ಅಥವಾ ಜಂಟಿ ಸಾಲಗಾರರಾಗಿ KCC ಪಡೆಯಬಹುದು, ವಯಸ್ಸು 18 ರಿಂದ 75 ರ ಒಳಗಿರಬೇಕು.",
      [ACRES, WORK_AGE], ask_en="Can we get KCC jointly?", ask_kn="ನಮಗೆ ಜಂಟಿಯಾಗಿ KCC ಸಿಗುತ್ತದೆಯೇ?", intro="age"),
    T("tkc-e3", E,
      "I am in a Self Help Group of {n} farmers. Most of us cultivate leased land, and we want credit as a group.",
      "ನಾನು {n} ರೈತರಿರುವ ಸ್ವಸಹಾಯ ಸಂಘದಲ್ಲಿದ್ದೇನೆ. ನಮ್ಮಲ್ಲಿ ಹೆಚ್ಚಿನವರು ಗುತ್ತಿಗೆ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಮಾಡುತ್ತಾರೆ, ಗುಂಪಾಗಿ ಸಾಲ ಬೇಕು.",
      "Self Help Groups of farmers, including tenant farmers and sharecroppers, are eligible for KCC.",
      "ಗೇಣಿದಾರರು ಮತ್ತು ಪಾಲು ಬೆಳೆಗಾರರನ್ನೂ ಒಳಗೊಂಡ ರೈತರ ಸ್ವಸಹಾಯ ಸಂಘಗಳು KCC ಗೆ ಅರ್ಹ.",
      [ch("n", [10, 12, 15]), WORK_AGE],
      ask_en="Is KCC possible for our SHG?", ask_kn="ನಮ್ಮ ಸ್ವಸಹಾಯ ಸಂಘಕ್ಕೆ KCC ಸಾಧ್ಯವೇ?"),
    T("tkc-e4", E,
      "I just turned 18 last month. My mother transferred {a} acres to my name and I now run the farm.",
      "ಕಳೆದ ತಿಂಗಳು ನನಗೆ 18 ವರ್ಷ ತುಂಬಿತು. ಅಮ್ಮ {a} ಎಕರೆ ನನ್ನ ಹೆಸರಿಗೆ ಮಾಡಿದ್ದಾರೆ, ಈಗ ನಾನೇ ಕೃಷಿ ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ.",
      "The minimum age for KCC is 18, which you have reached, and you are now an owner cultivator.",
      "KCC ಗೆ ಕನಿಷ್ಠ ವಯಸ್ಸು 18, ಅದನ್ನು ನೀವು ತಲುಪಿದ್ದೀರಿ, ಮತ್ತು ಈಗ ಸ್ವಂತ ಜಮೀನಿನ ರೈತರು.",
      [ACRES, ch("age", [18])]),
    T("tkc-e5", E,
      "I own {a} acres of {crop}. Besides cultivation costs, I also need money to store and market the harvest and for some household expenses.",
      "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಇದೆ. ಸಾಗುವಳಿ ಖರ್ಚಿನ ಜೊತೆಗೆ ಫಸಲು ಸಂಗ್ರಹಣೆ, ಮಾರಾಟ ಮತ್ತು ಸ್ವಲ್ಪ ಮನೆಖರ್ಚಿಗೂ ಹಣ ಬೇಕು.",
      "KCC covers crop cultivation, post-harvest and marketing expenses, and household consumption needs; owner cultivators aged 18 to 75 are eligible.",
      "KCC ಬೆಳೆ ಸಾಗುವಳಿ, ಕೊಯ್ಲಿನ ನಂತರದ ಮತ್ತು ಮಾರಾಟದ ಖರ್ಚು ಹಾಗೂ ಮನೆಯ ಬಳಕೆಯ ಅಗತ್ಯಗಳಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ; 18 ರಿಂದ 75 ವರ್ಷದ ಸ್ವಂತ ಜಮೀನಿನ ರೈತರು ಅರ್ಹರು.",
      [ACRES, CROPS, WORK_AGE], intro="age"),
    T("tkc-e6", E,
      "The {a} acres I farm are mine. My married daughter is my legal heir and is ready to sign the loan as co-borrower.",
      "ನಾನು ಕೃಷಿ ಮಾಡುವ {a} ಎಕರೆ ನನ್ನದೇ. ಮದುವೆಯಾದ ನನ್ನ ಮಗಳು ನನ್ನ ಕಾನೂನುಬದ್ಧ ವಾರಸುದಾರರು; ಸಾಲಕ್ಕೆ ಸಹ-ಸಾಲಗಾರರಾಗಿ ಸಹಿ ಹಾಕಲು ಸಿದ್ಧರಿದ್ದಾರೆ.",
      "Applicants up to 75 can get KCC; as a senior citizen you need a legal-heir co-borrower, and your daughter fulfils that.",
      "75 ವರ್ಷದವರೆಗಿನವರು KCC ಪಡೆಯಬಹುದು; ಹಿರಿಯ ನಾಗರಿಕರಾಗಿ ನಿಮಗೆ ವಾರಸುದಾರ ಸಹ-ಸಾಲಗಾರರು ಬೇಕು, ನಿಮ್ಮ ಮಗಳು ಆ ಷರತ್ತು ಪೂರೈಸುತ್ತಾರೆ.",
      [ACRES, ch("age", [68, 71, 73, 75])], intro="age"),
    T("tkc-e7", E,
      "I do inland fish farming in a village tank that I take on lease every year. I need working capital for fish seed and feed.",
      "ಪ್ರತಿ ವರ್ಷ ಗುತ್ತಿಗೆಗೆ ತೆಗೆದುಕೊಳ್ಳುವ ಹಳ್ಳಿಯ ಕೆರೆಯಲ್ಲಿ ಒಳನಾಡು ಮೀನು ಸಾಕಣೆ ಮಾಡುತ್ತೇನೆ. ಮೀನುಮರಿ ಮತ್ತು ಆಹಾರಕ್ಕೆ ದುಡಿಯುವ ಬಂಡವಾಳ ಬೇಕು.",
      "KCC also covers working capital for fisheries; interest support for farmers only in fisheries or animal husbandry is on up to Rs 2 lakh, and the bank sets your limit.",
      "KCC ಮೀನುಗಾರಿಕೆಯ ದುಡಿಯುವ ಬಂಡವಾಳಕ್ಕೂ ಅನ್ವಯಿಸುತ್ತದೆ; ಮೀನುಗಾರಿಕೆ ಅಥವಾ ಪಶುಸಂಗೋಪನೆ ಮಾತ್ರ ಮಾಡುವ ರೈತರಿಗೆ ಬಡ್ಡಿ ಸಹಾಯ ರೂ.2 ಲಕ್ಷದವರೆಗೆ, ಮಿತಿಯನ್ನು ಬ್ಯಾಂಕ್ ನಿರ್ಧರಿಸುತ್ತದೆ.",
      [WORK_AGE], intro="age"),
    T("tkc-e8", E,
      "I have no farmland, but I keep {cows} milch cows and supply milk to the dairy cooperative. I want KCC for cattle feed.",
      "ನನಗೆ ಕೃಷಿ ಜಮೀನು ಇಲ್ಲ, ಆದರೆ {cows} ಹಾಲು ಕೊಡುವ ಹಸುಗಳನ್ನು ಸಾಕಿ ಹಾಲು ಸಹಕಾರ ಸಂಘಕ್ಕೆ ಹಾಲು ಹಾಕುತ್ತೇನೆ. ಪಶು ಆಹಾರಕ್ಕೆ KCC ಬೇಕು.",
      "KCC covers working capital for animal husbandry, including for farmers engaged only in dairy; interest support for them is on up to Rs 2 lakh.",
      "ಹೈನುಗಾರಿಕೆ ಮಾತ್ರ ಮಾಡುವವರು ಸೇರಿ ಪಶುಸಂಗೋಪನೆಯ ದುಡಿಯುವ ಬಂಡವಾಳಕ್ಕೆ KCC ಅನ್ವಯಿಸುತ್ತದೆ; ಅವರಿಗೆ ಬಡ್ಡಿ ಸಹಾಯ ರೂ.2 ಲಕ್ಷದವರೆಗೆ.",
      [ch("cows", [3, 5, 6]), WORK_AGE], intro="age"),
    T("tkc-n1", N,
      "I am still studying in PU college. My father wants the Kisan Credit Card for our {a} acres to be taken in my name.",
      "ನಾನು ಇನ್ನೂ ಪಿಯು ಕಾಲೇಜಿನಲ್ಲಿ ಓದುತ್ತಿದ್ದೇನೆ. ನಮ್ಮ {a} ಎಕರೆಗೆ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ನನ್ನ ಹೆಸರಿನಲ್ಲಿ ಮಾಡಿಸಬೇಕು ಎಂದು ತಂದೆ ಬಯಸುತ್ತಾರೆ.",
      "A KCC borrower must be at least 18 years old; at your age the card cannot be issued in your name (your father can apply in his own name).",
      "KCC ಸಾಲಗಾರರಿಗೆ ಕನಿಷ್ಠ 18 ವರ್ಷ ಆಗಿರಬೇಕು; ನಿಮ್ಮ ವಯಸ್ಸಿನಲ್ಲಿ ನಿಮ್ಮ ಹೆಸರಿಗೆ ಕಾರ್ಡ್ ಕೊಡಲು ಸಾಧ್ಯವಿಲ್ಲ (ನಿಮ್ಮ ತಂದೆ ತಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಅರ್ಜಿ ಹಾಕಬಹುದು).",
      [ACRES, ch("age", [16, 17])], intro="age"),
    T("tkc-n2", N,
      "I still supervise farming on my {a} acres and want to open a fresh KCC account.",
      "ನನ್ನ {a} ಎಕರೆಯ ಕೃಷಿಯನ್ನು ಈಗಲೂ ನಾನೇ ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ, ಹೊಸ KCC ಖಾತೆ ತೆರೆಯಬೇಕು.",
      "The upper age limit for a Kisan Credit Card is 75 years, so a new card cannot be issued to you; a younger family member who cultivates can apply.",
      "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್‌ಗೆ ಗರಿಷ್ಠ ವಯಸ್ಸಿನ ಮಿತಿ 75 ವರ್ಷ, ಆದ್ದರಿಂದ ನಿಮಗೆ ಹೊಸ ಕಾರ್ಡ್ ಸಿಗುವುದಿಲ್ಲ; ಕೃಷಿ ಮಾಡುವ ಕುಟುಂಬದ ಕಿರಿಯ ಸದಸ್ಯರು ಅರ್ಜಿ ಹಾಕಬಹುದು.",
      [ACRES, ch("age", [77, 79, 82])], intro="age"),
    T("tkc-n3", N,
      "I am a salaried software employee in Bengaluru. I have no land and do no farming, dairy or fishing. A friend said KCC gives cheap loans.",
      "ನಾನು ಬೆಂಗಳೂರಿನಲ್ಲಿ ಸಂಬಳ ಪಡೆಯುವ ಸಾಫ್ಟ್‌ವೇರ್ ಉದ್ಯೋಗಿ. ಜಮೀನು ಇಲ್ಲ, ಕೃಷಿ, ಹೈನುಗಾರಿಕೆ ಅಥವಾ ಮೀನುಗಾರಿಕೆ ಏನೂ ಮಾಡುವುದಿಲ್ಲ. KCC ಯಲ್ಲಿ ಕಡಿಮೆ ಬಡ್ಡಿ ಸಾಲ ಸಿಗುತ್ತದೆ ಎಂದು ಸ್ನೇಹಿತರು ಹೇಳಿದರು.",
      "KCC is only for farmers, sharecroppers, tenants, farmer groups and those in allied activities like dairy or fisheries; a salaried person with no farming activity does not qualify.",
      "KCC ರೈತರು, ಪಾಲು ಬೆಳೆಗಾರರು, ಗೇಣಿದಾರರು, ರೈತರ ಗುಂಪುಗಳು ಮತ್ತು ಹೈನುಗಾರಿಕೆ ಅಥವಾ ಮೀನುಗಾರಿಕೆಯಂತಹ ಸಂಬಂಧಿತ ಚಟುವಟಿಕೆ ಮಾಡುವವರಿಗೆ ಮಾತ್ರ; ಕೃಷಿ ಚಟುವಟಿಕೆ ಇಲ್ಲದ ಸಂಬಳದಾರರು ಅರ್ಹರಲ್ಲ.",
      [], intro="plain"),
    T("tkc-v1", V,
      "I own {a} acres. My only son works in Dubai, and I don't know whether he can sign as co-borrower from there.",
      "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಒಬ್ಬನೇ ಮಗ ದುಬೈನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ, ಅಲ್ಲಿಂದ ಸಹ-ಸಾಲಗಾರನಾಗಿ ಸಹಿ ಹಾಕಬಹುದೇ ಗೊತ್ತಿಲ್ಲ.",
      "Senior citizen applicants need a legal-heir co-borrower; whether your son can join from abroad must be confirmed with the bank.",
      "ಹಿರಿಯ ನಾಗರಿಕ ಅರ್ಜಿದಾರರಿಗೆ ವಾರಸುದಾರ ಸಹ-ಸಾಲಗಾರರು ಬೇಕು; ನಿಮ್ಮ ಮಗ ವಿದೇಶದಿಂದ ಸೇರಬಹುದೇ ಎಂದು ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES, ch("age", [66, 69, 72])], intro="age"),
    T("tkc-v2", V,
      "I already have an active KCC with a cooperative society for my {a} acres. Now I want another KCC from a nationalised bank for the same land.",
      "ನನ್ನ {a} ಎಕರೆಗೆ ಸಹಕಾರ ಸಂಘದಲ್ಲಿ ಈಗಾಗಲೇ ಚಾಲ್ತಿಯಲ್ಲಿರುವ KCC ಇದೆ. ಈಗ ಅದೇ ಜಮೀನಿಗೆ ರಾಷ್ಟ್ರೀಕೃತ ಬ್ಯಾಂಕ್‌ನಿಂದ ಇನ್ನೊಂದು KCC ಬೇಕು.",
      "You are a farmer, but a second card on the same land depends on the bank's assessment of your existing loan and repayment capacity; the bank must decide.",
      "ನೀವು ರೈತರೇ, ಆದರೆ ಅದೇ ಜಮೀನಿಗೆ ಎರಡನೇ ಕಾರ್ಡ್ ನಿಮ್ಮ ಹಳೆಯ ಸಾಲ ಮತ್ತು ಮರುಪಾವತಿ ಸಾಮರ್ಥ್ಯವನ್ನು ಬ್ಯಾಂಕ್ ನೋಡಿ ತೀರ್ಮಾನಿಸುತ್ತದೆ.",
      [ACRES, WORK_AGE]),
    T("tkc-v3", V,
      "I own {a} acres. Two years ago I could not repay a gold loan on time and the bank says my credit score is low.",
      "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಎರಡು ವರ್ಷದ ಹಿಂದೆ ಚಿನ್ನದ ಸಾಲವನ್ನು ಸಮಯಕ್ಕೆ ತೀರಿಸಲಾಗಲಿಲ್ಲ, ನನ್ನ ಕ್ರೆಡಿಟ್ ಸ್ಕೋರ್ ಕಡಿಮೆ ಇದೆ ಎಂದು ಬ್ಯಾಂಕ್ ಹೇಳುತ್ತಿದೆ.",
      "You meet the basic KCC eligibility, but sanction depends on the bank's view of your repayment record; the bank must confirm.",
      "KCC ಯ ಮೂಲ ಅರ್ಹತೆ ಇದೆ, ಆದರೆ ಮಂಜೂರಾತಿ ನಿಮ್ಮ ಮರುಪಾವತಿ ದಾಖಲೆಯನ್ನು ಬ್ಯಾಂಕ್ ನೋಡಿ ನಿರ್ಧರಿಸುತ್ತದೆ; ಬ್ಯಾಂಕ್ ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES, WORK_AGE]),
])

# ================================================================== 04 Soil Health Card
TPL["shc"] = dict(counts={E: 36, N: 18, V: 14}, templates=[
    T("tsh-e1", E,
      "Our soil health card was made {y} years ago. Since then I have changed crops on my {a} acres and want a fresh soil test.",
      "ನಮ್ಮ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ {y} ವರ್ಷಗಳ ಹಿಂದೆ ಮಾಡಿದ್ದು. ಅಂದಿನಿಂದ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಬೆಳೆ ಬದಲಾಯಿಸಿದ್ದೇನೆ, ಹೊಸದಾಗಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಬೇಕು.",
      "Any farmer can apply for soil testing of their land through the agriculture office, and the test and card are free.",
      "ಯಾವುದೇ ರೈತರು ತಮ್ಮ ಜಮೀನಿನ ಮಣ್ಣು ಪರೀಕ್ಷೆಗೆ ಕೃಷಿ ಕಚೇರಿ ಮೂಲಕ ಅರ್ಜಿ ಹಾಕಬಹುದು, ಪರೀಕ್ಷೆ ಮತ್ತು ಚೀಟಿ ಉಚಿತ.",
      [ACRES, ch("y", [3, 4, 6])]),
    T("tsh-e2", E,
      "The leaves of my {hc} on {a} acres are turning yellow. I want to know the pH and micronutrient levels of my soil and the right fertiliser dose.",
      "ನನ್ನ {a} ಎಕರೆಯ {hc_kn} ಗಿಡಗಳ ಎಲೆಗಳು ಹಳದಿ ಆಗುತ್ತಿವೆ. ಮಣ್ಣಿನ pH, ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶಗಳ ಮಟ್ಟ ಮತ್ತು ಸರಿಯಾದ ಗೊಬ್ಬರದ ಪ್ರಮಾಣ ತಿಳಿಯಬೇಕು.",
      "The Soil Health Card tests 12 parameters including pH and micronutrients (Zn, Fe, Cu, Mn, B) and gives fertiliser recommendations; all farmers are eligible.",
      "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿಯಲ್ಲಿ pH ಮತ್ತು ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶಗಳು (Zn, Fe, Cu, Mn, B) ಸೇರಿ 12 ಅಂಶಗಳ ಪರೀಕ್ಷೆ ಮತ್ತು ಗೊಬ್ಬರ ಶಿಫಾರಸು ಸಿಗುತ್ತದೆ; ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು.",
      [ACRES, HORTI]),
    T("tsh-e3", E,
      "I am a {cat} farmer with {a} acres and want my soil tested, but I cannot afford lab charges.",
      "ನಾನು {a} ಎಕರೆ ಇರುವ {cat_kn} ರೈತ. ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಬೇಕು, ಆದರೆ ಪ್ರಯೋಗಾಲಯದ ಶುಲ್ಕ ಕಟ್ಟುವ ಶಕ್ತಿ ಇಲ್ಲ.",
      "All farmers are eligible, and there is no fee: sample collection, testing and the card are paid for by the scheme.",
      "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು, ಯಾವುದೇ ಶುಲ್ಕ ಇಲ್ಲ: ಮಾದರಿ ಸಂಗ್ರಹ, ಪರೀಕ್ಷೆ ಮತ್ತು ಚೀಟಿಯ ವೆಚ್ಚವನ್ನು ಯೋಜನೆಯೇ ಭರಿಸುತ್ತದೆ.",
      [ACRES, CATS]),
    T("tsh-e4", E,
      "I am a sharecropper on {a} acres; the land belongs to someone else, but I decide the fertiliser.",
      "ನಾನು {a} ಎಕರೆಯಲ್ಲಿ ಪಾಲು ಬೆಳೆಗಾರ; ಜಮೀನು ಬೇರೆಯವರದು, ಆದರೆ ಗೊಬ್ಬರ ಏನು ಹಾಕಬೇಕು ಎಂದು ನಾನೇ ತೀರ್ಮಾನಿಸುತ್ತೇನೆ.",
      "The scheme applies to all farmers and lists no land-ownership condition; you can request testing for the field you cultivate.",
      "ಯೋಜನೆ ಎಲ್ಲಾ ರೈತರಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ, ಜಮೀನಿನ ಮಾಲೀಕತ್ವದ ಷರತ್ತು ಇಲ್ಲ; ನೀವು ಕೃಷಿ ಮಾಡುವ ಹೊಲಕ್ಕೆ ಪರೀಕ್ಷೆ ಕೇಳಬಹುದು.",
      [ACRES]),
    T("tsh-e5", E,
      "I grow vegetables on just {g} guntas of land behind my house in the village.",
      "ಹಳ್ಳಿಯಲ್ಲಿ ಮನೆಯ ಹಿಂದಿನ ಕೇವಲ {g} ಗುಂಟೆ ಜಮೀನಿನಲ್ಲಿ ತರಕಾರಿ ಬೆಳೆಯುತ್ತೇನೆ.",
      "There is no minimum land size; every farmer, however small the holding, can get the free soil test.",
      "ಕನಿಷ್ಠ ಜಮೀನಿನ ಮಿತಿ ಇಲ್ಲ; ಎಷ್ಟೇ ಸಣ್ಣ ಹಿಡುವಳಿ ಇದ್ದರೂ ಪ್ರತಿಯೊಬ್ಬ ರೈತರೂ ಉಚಿತ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಪಡೆಯಬಹುದು.",
      [ch("g", [10, 15, 20])]),
    T("tsh-n1", N,
      "I am a real-estate developer. I want soil tests for a housing layout I am building near the highway.",
      "ನಾನು ರಿಯಲ್ ಎಸ್ಟೇಟ್ ಡೆವಲಪರ್. ಹೆದ್ದಾರಿ ಬಳಿ ನಿರ್ಮಿಸುತ್ತಿರುವ ವಸತಿ ಬಡಾವಣೆಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಬೇಕು.",
      "Soil Health Cards are for farmers' agricultural land and fertiliser advice; soil testing for construction is not part of the scheme.",
      "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ರೈತರ ಕೃಷಿ ಜಮೀನು ಮತ್ತು ಗೊಬ್ಬರ ಸಲಹೆಗೆ ಮಾತ್ರ; ಕಟ್ಟಡ ನಿರ್ಮಾಣಕ್ಕಾಗಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಯೋಜನೆಯ ಭಾಗವಲ್ಲ.",
      [], intro="plain"),
    T("tsh-n2", N,
      "I am a BSc student and do not farm. I want free soil health cards for samples collected from our college campus for my project.",
      "ನಾನು ಬಿಎಸ್ಸಿ ಓದುತ್ತಿದ್ದೇನೆ, ಕೃಷಿ ಮಾಡುವುದಿಲ್ಲ. ನನ್ನ ಪ್ರಾಜೆಕ್ಟ್‌ಗಾಗಿ ಕಾಲೇಜು ಆವರಣದಿಂದ ಸಂಗ್ರಹಿಸಿದ ಮಾದರಿಗಳಿಗೆ ಉಚಿತ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಬೇಕು.",
      "The scheme issues cards to farmers for their farm land; samples from a college campus for a student project are not covered.",
      "ಯೋಜನೆಯಲ್ಲಿ ರೈತರಿಗೆ ಅವರ ಕೃಷಿ ಜಮೀನಿಗೆ ಚೀಟಿ ನೀಡಲಾಗುತ್ತದೆ; ವಿದ್ಯಾರ್ಥಿ ಪ್ರಾಜೆಕ್ಟ್‌ಗಾಗಿ ಕಾಲೇಜು ಆವರಣದ ಮಾದರಿಗಳು ಒಳಪಡುವುದಿಲ್ಲ.",
      [], intro="plain"),
    T("tsh-n3", N,
      "My land was converted to residential (non-agricultural) use and I am building a house with a lawn there. No crops are grown on it.",
      "ನನ್ನ ಜಮೀನನ್ನು ವಸತಿ (ಕೃಷಿಯೇತರ) ಬಳಕೆಗೆ ಪರಿವರ್ತಿಸಲಾಗಿದೆ, ಅಲ್ಲಿ ಹುಲ್ಲುಹಾಸಿನೊಂದಿಗೆ ಮನೆ ಕಟ್ಟುತ್ತಿದ್ದೇನೆ. ಅಲ್ಲಿ ಯಾವ ಬೆಳೆಯೂ ಇಲ್ಲ.",
      "The card is meant for farmers' cultivated land; converted non-agricultural land with no crops is not covered.",
      "ಚೀಟಿ ರೈತರ ಸಾಗುವಳಿ ಜಮೀನಿಗೆ ಮಾತ್ರ; ಬೆಳೆ ಇಲ್ಲದ, ಕೃಷಿಯೇತರಕ್ಕೆ ಪರಿವರ್ತಿತ ಜಮೀನು ಒಳಪಡುವುದಿಲ್ಲ.",
      [], intro="plain"),
    T("tsh-v1", V,
      "Along with the soil, I want the borewell water on my {a} acres tested for salt content.",
      "ಮಣ್ಣಿನ ಜೊತೆಗೆ ನನ್ನ {a} ಎಕರೆಯ ಕೊಳವೆಬಾವಿ ನೀರಿನ ಉಪ್ಪಿನ ಅಂಶವನ್ನೂ ಪರೀಕ್ಷಿಸಬೇಕು.",
      "You are eligible for the free soil test (12 soil parameters), but water testing is not listed under the scheme; ask the soil testing lab whether it can be done.",
      "ಉಚಿತ ಮಣ್ಣು ಪರೀಕ್ಷೆಗೆ (12 ಮಣ್ಣಿನ ಅಂಶಗಳು) ನೀವು ಅರ್ಹರು, ಆದರೆ ನೀರಿನ ಪರೀಕ್ಷೆ ಯೋಜನೆಯ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ; ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯದಲ್ಲಿ ವಿಚಾರಿಸಿ.",
      [ACRES], ask_en="Is that included in the Soil Health Card scheme?", ask_kn="ಇದು ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಯೋಜನೆಯಲ್ಲಿ ಸೇರಿದೆಯೇ?"),
    T("tsh-v2", V,
      "I heard soil sampling happens only in selected villages each year. The RSK has not told me whether our village is included this year. I have {a} acres.",
      "ಪ್ರತಿ ವರ್ಷ ಆಯ್ದ ಹಳ್ಳಿಗಳಲ್ಲಿ ಮಾತ್ರ ಮಣ್ಣಿನ ಮಾದರಿ ಸಂಗ್ರಹ ನಡೆಯುತ್ತದೆ ಎಂದು ಕೇಳಿದ್ದೇನೆ. ಈ ವರ್ಷ ನಮ್ಮ ಹಳ್ಳಿ ಸೇರಿದೆಯೇ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ತಿಳಿಸಿಲ್ಲ. ನನಗೆ {a} ಎಕರೆ ಇದೆ.",
      "All farmers are covered in principle, but sampling follows the State Annual Action Plan; the officer must confirm whether your village is in this year's plan.",
      "ತತ್ವದಲ್ಲಿ ಎಲ್ಲಾ ರೈತರೂ ಒಳಪಡುತ್ತಾರೆ, ಆದರೆ ಮಾದರಿ ಸಂಗ್ರಹ ರಾಜ್ಯ ವಾರ್ಷಿಕ ಕ್ರಿಯಾ ಯೋಜನೆಯಂತೆ ನಡೆಯುತ್ತದೆ; ಈ ವರ್ಷದ ಯೋಜನೆಯಲ್ಲಿ ನಿಮ್ಮ ಹಳ್ಳಿ ಇದೆಯೇ ಎಂದು ಅಧಿಕಾರಿ ಖಚಿತಪಡಿಸಬೇಕು.",
      [ACRES]),
    T("tsh-v3", V,
      "I want my soil test report to be used for organic certification of my {a} acres.",
      "ನನ್ನ {a} ಎಕರೆಯ ಸಾವಯವ ಪ್ರಮಾಣೀಕರಣಕ್ಕೆ ಮಣ್ಣು ಪರೀಕ್ಷಾ ವರದಿ ಬಳಸಬೇಕು.",
      "You can get the free card (nutrient status and fertiliser advice), but whether it is accepted for organic certification is not stated; check with the certifying agency.",
      "ಉಚಿತ ಚೀಟಿ (ಪೋಷಕಾಂಶ ಸ್ಥಿತಿ ಮತ್ತು ಗೊಬ್ಬರ ಸಲಹೆ) ಪಡೆಯಬಹುದು, ಆದರೆ ಸಾವಯವ ಪ್ರಮಾಣೀಕರಣಕ್ಕೆ ಮಾನ್ಯವೇ ಎಂದು ಹೇಳಿಲ್ಲ; ಪ್ರಮಾಣೀಕರಣ ಸಂಸ್ಥೆಯಲ್ಲಿ ವಿಚಾರಿಸಿ.",
      [ACRES], ask_en="Will the Soil Health Card work for this?", ask_kn="ಇದಕ್ಕೆ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಸಾಕಾಗುತ್ತದೆಯೇ?"),
])

# ================================================================== 05 PMKSY-PDMC
TPL["pmksy-pdmc"] = dict(counts={E: 32, N: 36, V: 16}, templates=[
    T("tpd-e1", E,
      "I am a marginal farmer with {a} acres of {veg}. My Aadhaar is linked to my bank and I want a BIS-marked sprinkler set from an approved company.",
      "ನಾನು {a} ಎಕರೆಯಲ್ಲಿ {veg_kn} ಬೆಳೆಯುವ ಅತಿಸಣ್ಣ ರೈತ. ನನ್ನ ಆಧಾರ್ ಬ್ಯಾಂಕ್‌ಗೆ ಜೋಡಣೆಯಾಗಿದೆ, ಅನುಮೋದಿತ ಕಂಪನಿಯಿಂದ BIS ಗುರುತಿನ ತುಂತುರು ಸೆಟ್ ಬೇಕು.",
      "All farmers qualify; small and marginal farmers get the higher 55% subsidy (central pattern), paid to your Aadhaar-linked account by DBT.",
      "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು; ಸಣ್ಣ ಮತ್ತು ಅತಿಸಣ್ಣ ರೈತರಿಗೆ ಹೆಚ್ಚಿನ 55% ಸಹಾಯಧನ (ಕೇಂದ್ರ ಮಾದರಿ), ಆಧಾರ್ ಜೋಡಿತ ಖಾತೆಗೆ DBT ಮೂಲಕ.",
      [ch("a", [1.25, 1.75, 2.25]), [{"veg": "tomato", "veg_kn": "ಟೊಮೆಟೊ"}, {"veg": "beans", "veg_kn": "ಬೀನ್ಸ್"},
                                     {"veg": "cabbage", "veg_kn": "ಎಲೆಕೋಸು"}]]),
    T("tpd-e2", E,
      "I am a {cat} farmer with {a} acres of {hc}. I want drip irrigation and will buy BIS-marked pipes. My Aadhaar is ready.",
      "ನಾನು {a} ಎಕರೆ {hc_kn} ಇರುವ {cat_kn} ರೈತ. ಹನಿ ನೀರಾವರಿ ಬೇಕು, BIS ಗುರುತಿನ ಪೈಪ್‌ಗಳನ್ನೇ ಖರೀದಿಸುತ್ತೇನೆ. ಆಧಾರ್ ಇದೆ.",
      "You meet all the conditions (Aadhaar, BIS-marked system, within 5 ha); attach your caste certificate, and check the current Karnataka top-up at the Horticulture Department.",
      "ಎಲ್ಲಾ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸುತ್ತೀರಿ (ಆಧಾರ್, BIS ಗುರುತಿನ ಉಪಕರಣ, 5 ಹೆಕ್ಟೇರ್ ಒಳಗೆ); ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ ಲಗತ್ತಿಸಿ, ಕರ್ನಾಟಕದ ಹೆಚ್ಚುವರಿ ಸಹಾಯಧನವನ್ನು ತೋಟಗಾರಿಕೆ ಇಲಾಖೆಯಲ್ಲಿ ಕೇಳಿ.",
      [ch("a", [2.25, 3.5, 4.5]), HORTI, CATS]),
    T("tpd-e3", E,
      "I got a subsidised drip system on this land {y} years ago and it is now worn out. I want to replace it on my {a} acres with a new BIS-marked system.",
      "{y} ವರ್ಷಗಳ ಹಿಂದೆ ಈ ಜಮೀನಿಗೆ ಸಹಾಯಧನದ ಹನಿ ವ್ಯವಸ್ಥೆ ಪಡೆದಿದ್ದೆ, ಈಗ ಅದು ಹಳೆಯದಾಗಿ ಹಾಳಾಗಿದೆ. ನನ್ನ {a} ಎಕರೆಗೆ BIS ಗುರುತಿನ ಹೊಸ ವ್ಯವಸ್ಥೆ ಹಾಕಬೇಕು.",
      "Subsidy on the same land is allowed once every 7 years; {y} years have passed, so you can apply again.",
      "ಒಂದೇ ಜಮೀನಿಗೆ 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಸಹಾಯಧನ ಸಿಗುತ್ತದೆ; {y} ವರ್ಷ ಕಳೆದಿರುವುದರಿಂದ ಮತ್ತೆ ಅರ್ಜಿ ಹಾಕಬಹುದು.",
      [ACRES, ch("y", [8, 9, 11, 12])]),
    T("tpd-e4", E,
      "My {hc} crop covers {ha} hectares and the whole area needs drip lines. My papers, including Aadhaar, are in order, and the company I picked sells only BIS-certified kits.",
      "ನನ್ನ {hc_kn} ಬೆಳೆ {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿದೆ, ಇಡೀ ಜಮೀನಿಗೆ ಹನಿ ಲೈನ್ ಹಾಕಿಸಬೇಕು. ಆಧಾರ್ ಸೇರಿ ನನ್ನ ದಾಖಲೆಗಳು ಸರಿಯಾಗಿವೆ, ನಾನು ಆಯ್ಕೆ ಮಾಡಿದ ಕಂಪನಿ BIS ಪ್ರಮಾಣಿತ ಕಿಟ್‌ಗಳನ್ನು ಮಾತ್ರ ಮಾರುತ್ತದೆ.",
      "You are eligible, but subsidy is given only up to 5 hectares per beneficiary; the area above 5 hectares gets no subsidy.",
      "ನೀವು ಅರ್ಹರು, ಆದರೆ ಪ್ರತಿ ಫಲಾನುಭವಿಗೆ 5 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ ಮಾತ್ರ ಸಹಾಯಧನ; 5 ಹೆಕ್ಟೇರ್‌ಗಿಂತ ಹೆಚ್ಚಿನ ವಿಸ್ತೀರ್ಣಕ್ಕೆ ಸಹಾಯಧನ ಇಲ್ಲ.",
      [ch("ha", [6, 7, 8]), HORTI]),
    T("tpd-e5", E,
      "Mine is not a small holding: I grow {crop} on {a} acres. I want BIS-marked sprinklers with subsidy and I have Aadhaar.",
      "ನನ್ನದು ಸಣ್ಣ ಹಿಡುವಳಿ ಅಲ್ಲ; {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಬೆಳೆಯುತ್ತೇನೆ. ಸಹಾಯಧನದಲ್ಲಿ BIS ಗುರುತಿನ ತುಂತುರು ನೀರಾವರಿ ಬೇಕು, ಆಧಾರ್ ಇದೆ.",
      "Small/marginal status changes only the rate, not eligibility; other farmers get 45% (central pattern) for BIS-marked systems up to 5 hectares.",
      "ಸಣ್ಣ/ಅತಿಸಣ್ಣ ವರ್ಗ ಸಹಾಯಧನದ ದರವನ್ನು ಮಾತ್ರ ಬದಲಿಸುತ್ತದೆ, ಅರ್ಹತೆಯನ್ನಲ್ಲ; ಇತರ ರೈತರಿಗೆ BIS ಗುರುತಿನ ಉಪಕರಣಕ್ಕೆ 5 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ 45% (ಕೇಂದ್ರ ಮಾದರಿ).",
      [ch("a", [6, 7.5, 9]), CROPS]),
    T("tpd-n1", N,
      "It has been {y} years since I installed subsidised drip on these {a} acres. Now I'd like a subsidy for a sprinkler set on the same field.",
      "ಈ {a} ಎಕರೆಯಲ್ಲಿ ಸಹಾಯಧನದ ಹನಿ ವ್ಯವಸ್ಥೆ ಹಾಕಿಸಿ {y} ವರ್ಷ ಆಗಿದೆ. ಈಗ ಅದೇ ಹೊಲಕ್ಕೆ ತುಂತುರು ಸೆಟ್‌ಗೂ ಸಹಾಯಧನ ಬೇಕು.",
      "Drip and sprinkler are both micro irrigation, and subsidised micro irrigation on the same land is allowed only once in 7 years.",
      "ಹನಿ ಮತ್ತು ತುಂತುರು ಎರಡೂ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ; ಒಂದೇ ಜಮೀನಿಗೆ ಸಹಾಯಧನದ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಮಾತ್ರ.",
      [ACRES, ch("y", [2, 3, 6])]),
    T("tpd-n2", N,
      "My neighbour is selling his old drip set, which has no BIS mark. I want to buy it for my {a} acres and claim the subsidy.",
      "ಪಕ್ಕದ ಜಮೀನಿನವರು BIS ಗುರುತು ಇಲ್ಲದ ತಮ್ಮ ಹಳೆಯ ಹನಿ ಸೆಟ್ ಮಾರುತ್ತಿದ್ದಾರೆ. ಅದನ್ನು ನನ್ನ {a} ಎಕರೆಗೆ ಖರೀದಿಸಿ ಸಹಾಯಧನ ಪಡೆಯಬೇಕು.",
      "Subsidy is paid only for BIS-marked systems and components; an unmarked second-hand set does not qualify.",
      "BIS ಗುರುತಿನ ಉಪಕರಣ ಮತ್ತು ಬಿಡಿಭಾಗಗಳಿಗೆ ಮಾತ್ರ ಸಹಾಯಧನ; ಗುರುತಿಲ್ಲದ ಹಳೆಯ ಸೆಟ್‌ಗೆ ಸಿಗುವುದಿಲ್ಲ.",
      [ACRES]),
    T("tpd-n3", N,
      "I don't want to share my Aadhaar number and would like the drip subsidy for my {a} acres paid by cheque.",
      "ನನ್ನ ಆಧಾರ್ ಸಂಖ್ಯೆ ಕೊಡಲು ಇಷ್ಟವಿಲ್ಲ, ನನ್ನ {a} ಎಕರೆಯ ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನವನ್ನು ಚೆಕ್ ಮೂಲಕ ಪಡೆಯಬೇಕು.",
      "Aadhaar is mandatory and the subsidy is paid only by DBT to your bank account; it cannot be given by cheque without Aadhaar.",
      "ಆಧಾರ್ ಕಡ್ಡಾಯ, ಸಹಾಯಧನ DBT ಮೂಲಕ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ ಮಾತ್ರ; ಆಧಾರ್ ಇಲ್ಲದೆ ಚೆಕ್ ಮೂಲಕ ಕೊಡಲು ಸಾಧ್ಯವಿಲ್ಲ.",
      [ACRES]),
    T("tpd-n4", N,
      "I only want subsidy to drill a new borewell and buy a motor for my {a} acres. I will keep flood irrigation; I don't want drip or sprinklers.",
      "ನನ್ನ {a} ಎಕರೆಗೆ ಹೊಸ ಕೊಳವೆಬಾವಿ ಕೊರೆಸಲು ಮತ್ತು ಮೋಟಾರ್ ಖರೀದಿಸಲು ಮಾತ್ರ ಸಹಾಯಧನ ಬೇಕು. ಹರಿ ನೀರಾವರಿಯನ್ನೇ ಮುಂದುವರಿಸುತ್ತೇನೆ; ಹನಿ ಅಥವಾ ತುಂತುರು ಬೇಡ.",
      "Under Per Drop More Crop, every asset or water source funded must be linked to a micro-irrigation (drip/sprinkler) system; a borewell for flood irrigation alone is not supported.",
      "ಪ್ರತಿ ಹನಿಗೆ ಹೆಚ್ಚು ಬೆಳೆ ಯೋಜನೆಯಲ್ಲಿ ಸಹಾಯಧನ ಪಡೆಯುವ ಪ್ರತಿಯೊಂದು ಆಸ್ತಿ ಅಥವಾ ನೀರಿನ ಮೂಲ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿಗೆ (ಹನಿ/ತುಂತುರು) ಜೋಡಣೆಯಾಗಿರಬೇಕು; ಹರಿ ನೀರಾವರಿಗಾಗಿ ಮಾತ್ರ ಕೊಳವೆಬಾವಿಗೆ ಸಹಾಯ ಇಲ್ಲ.",
      [ACRES]),
    T("tpd-n5", N,
      "I am a Nepali citizen working in Karnataka. I cultivate {a} acres on lease and want drip subsidy.",
      "ನಾನು ಕರ್ನಾಟಕದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಿರುವ ನೇಪಾಳದ ಪ್ರಜೆ. {a} ಎಕರೆ ಗುತ್ತಿಗೆ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ, ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನ ಬೇಕು.",
      "The applicant must be a citizen of India; as a Nepali citizen you cannot get this subsidy.",
      "ಅರ್ಜಿದಾರರು ಭಾರತದ ಪ್ರಜೆ ಆಗಿರಬೇಕು; ನೇಪಾಳದ ಪ್ರಜೆಯಾಗಿ ನಿಮಗೆ ಈ ಸಹಾಯಧನ ಸಿಗುವುದಿಲ್ಲ.",
      [ACRES], intro="plain"),
    T("tpd-v1", V,
      "I bought these {a} acres two years ago. The previous owner may have taken a drip subsidy on this land, but I have no records.",
      "ಈ {a} ಎಕರೆಯನ್ನು ಎರಡು ವರ್ಷದ ಹಿಂದೆ ಖರೀದಿಸಿದೆ. ಹಿಂದಿನ ಮಾಲೀಕರು ಈ ಜಮೀನಿಗೆ ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನ ಪಡೆದಿದ್ದರೋ ಏನೋ, ನನ್ನ ಬಳಿ ದಾಖಲೆ ಇಲ್ಲ.",
      "The 7-year rule applies to the land; the department must check whether micro-irrigation subsidy was given on these survey numbers in the last 7 years.",
      "7 ವರ್ಷದ ನಿಯಮ ಜಮೀನಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆ; ಕಳೆದ 7 ವರ್ಷಗಳಲ್ಲಿ ಈ ಸರ್ವೆ ನಂಬರ್‌ಗಳಿಗೆ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ ಸಹಾಯಧನ ಕೊಡಲಾಗಿದೆಯೇ ಎಂದು ಇಲಾಖೆ ಪರಿಶೀಲಿಸಬೇಕು.",
      [ACRES]),
    T("tpd-v2", V,
      "The dealer says his drip pipes are 'good quality', but I can't find a BIS mark on the box. I want the subsidy for my {a} acres.",
      "ಡೀಲರ್ ತನ್ನ ಹನಿ ಪೈಪ್‌ಗಳು 'ಉತ್ತಮ ಗುಣಮಟ್ಟದವು' ಎನ್ನುತ್ತಾನೆ, ಆದರೆ ಪೆಟ್ಟಿಗೆಯ ಮೇಲೆ BIS ಗುರುತು ಕಾಣುತ್ತಿಲ್ಲ. ನನ್ನ {a} ಎಕರೆಗೆ ಸಹಾಯಧನ ಬೇಕು.",
      "Only BIS-marked systems get the subsidy; confirm the BIS marking (or buy from an approved company) before purchase.",
      "BIS ಗುರುತಿನ ಉಪಕರಣಕ್ಕೆ ಮಾತ್ರ ಸಹಾಯಧನ; ಖರೀದಿಸುವ ಮೊದಲು BIS ಗುರುತನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ (ಅಥವಾ ಅನುಮೋದಿತ ಕಂಪನಿಯಿಂದ ಖರೀದಿಸಿ).",
      [ACRES]),
    T("tpd-v3", V,
      "Our {a} acres are joint family land in my grandfather's name; it has not been divided among us.",
      "ನಮ್ಮ {a} ಎಕರೆ ಅಜ್ಜನ ಹೆಸರಿನಲ್ಲಿರುವ ಅವಿಭಕ್ತ ಕುಟುಂಬದ ಜಮೀನು; ನಮ್ಮಲ್ಲಿ ಇನ್ನೂ ಭಾಗ ಆಗಿಲ್ಲ.",
      "Proof of agricultural land is required; whether you can apply for undivided land in your grandfather's name must be confirmed by the department.",
      "ಕೃಷಿ ಜಮೀನಿನ ದಾಖಲೆ ಕಡ್ಡಾಯ; ಅಜ್ಜನ ಹೆಸರಿನ ಅವಿಭಕ್ತ ಜಮೀನಿಗೆ ನೀವು ಅರ್ಜಿ ಹಾಕಬಹುದೇ ಎಂದು ಇಲಾಖೆ ಖಚಿತಪಡಿಸಬೇಕು.",
      [ch("a", [4, 6, 9])]),
])

# ================================================================== 06 PM-KUSUM
TPL["pm-kusum"] = dict(counts={E: 32, N: 32, V: 16}, templates=[
    T("tku-e1", E,
      "There is no power line near my {a} acres, and I run a {hp} HP diesel pump. I want to switch to a solar pump of the same size.",
      "ನನ್ನ {a} ಎಕರೆಯ ಹತ್ತಿರ ವಿದ್ಯುತ್ ಲೈನ್ ಇಲ್ಲ, {hp} HP ಡೀಸೆಲ್ ಪಂಪ್ ಓಡಿಸುತ್ತೇನೆ. ಅಷ್ಟೇ ಸಾಮರ್ಥ್ಯದ ಸೋಲಾರ್ ಪಂಪ್‌ಗೆ ಬದಲಾಯಿಸಬೇಕು.",
      "Component B replaces diesel pumps in off-grid areas; pumps above 7.5 HP are allowed, but the subsidy is calculated only up to the 7.5 HP level.",
      "ಘಟಕ-ಬಿ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಪ್ರದೇಶದ ಡೀಸೆಲ್ ಪಂಪ್‌ಗಳನ್ನು ಬದಲಿಸುತ್ತದೆ; 7.5 HP ಗಿಂತ ದೊಡ್ಡ ಪಂಪ್‌ಗೆ ಅವಕಾಶ ಇದೆ, ಆದರೆ ಸಹಾಯಧನ 7.5 HP ಮಟ್ಟದವರೆಗೆ ಮಾತ್ರ.",
      [ACRES, ch("hp", [9, 10])]),
    T("tku-e2", E,
      "Our Water User Association irrigates {a} acres with diesel pumps; there is no electricity in that area. We want solar pumps for the group.",
      "ನಮ್ಮ ನೀರು ಬಳಕೆದಾರರ ಸಂಘ ಡೀಸೆಲ್ ಪಂಪ್‌ಗಳಿಂದ {a} ಎಕರೆಗೆ ನೀರು ಹಾಯಿಸುತ್ತದೆ; ಆ ಪ್ರದೇಶದಲ್ಲಿ ವಿದ್ಯುತ್ ಇಲ್ಲ. ಸಂಘಕ್ಕೆ ಸೋಲಾರ್ ಪಂಪ್ ಬೇಕು.",
      "Water User Associations are eligible under Component B for standalone solar pumps in off-grid areas.",
      "ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಪ್ರದೇಶದಲ್ಲಿ ಸ್ವತಂತ್ರ ಸೋಲಾರ್ ಪಂಪ್‌ಗಳಿಗೆ ಘಟಕ-ಬಿ ಯಡಿ ನೀರು ಬಳಕೆದಾರರ ಸಂಘಗಳು ಅರ್ಹ.",
      [ch("a", [25, 40, 60])],
      ask_en="Can our association apply under PM-KUSUM?", ask_kn="ನಮ್ಮ ಸಂಘ ಪಿಎಂ-ಕುಸುಮ್‌ನಲ್ಲಿ ಅರ್ಜಿ ಹಾಕಬಹುದಾ?"),
    T("tku-e3", E,
      "Our gram panchayat has {a} acres of barren land {km} km from the electricity sub-station. The members want a solar power plant on it.",
      "ನಮ್ಮ ಗ್ರಾಮ ಪಂಚಾಯಿತಿಗೆ ವಿದ್ಯುತ್ ಉಪಕೇಂದ್ರದಿಂದ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನು ಇದೆ. ಅಲ್ಲಿ ಸೋಲಾರ್ ವಿದ್ಯುತ್ ಘಟಕ ಹಾಕಬೇಕೆಂದು ಸದಸ್ಯರು ಬಯಸುತ್ತಾರೆ.",
      "Panchayats are eligible under Component A for 500 kW to 2 MW plants on barren land within 5 km of a sub-station.",
      "ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿನ ಬಂಜರು ಜಮೀನಿನಲ್ಲಿ 500 kW ನಿಂದ 2 MW ಘಟಕಗಳಿಗೆ ಘಟಕ-ಎ ಯಡಿ ಪಂಚಾಯಿತಿಗಳು ಅರ್ಹ.",
      [ch("a", [5, 7, 9]), ch("km", [1.5, 2.5, 4.5])],
      ask_en="Is our panchayat eligible under PM-KUSUM?", ask_kn="ನಮ್ಮ ಪಂಚಾಯಿತಿ ಪಿಎಂ-ಕುಸುಮ್‌ಗೆ ಅರ್ಹವೇ?"),
    T("tku-e4", E,
      "I have {a} acres of rocky, uncultivable land {km} km from a sub-station. I can't invest myself, so I want to lease it to a solar developer.",
      "ಉಪಕೇಂದ್ರದಿಂದ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಕಲ್ಲುಮಯ, ಸಾಗುವಳಿಗೆ ಯೋಗ್ಯವಲ್ಲದ ಜಮೀನು ಇದೆ. ನಾನೇ ಹಣ ಹೂಡಲು ಸಾಧ್ಯವಿಲ್ಲ, ಸೋಲಾರ್ ಡೆವಲಪರ್‌ಗೆ ಗುತ್ತಿಗೆ ಕೊಡಬೇಕು.",
      "Under Component A, farmers can either set up the plant themselves or lease land within 5 km of a sub-station to a developer.",
      "ಘಟಕ-ಎ ಯಡಿ ರೈತರು ತಾವೇ ಘಟಕ ಹಾಕಬಹುದು ಅಥವಾ ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿನ ಜಮೀನನ್ನು ಡೆವಲಪರ್‌ಗೆ ಗುತ್ತಿಗೆ ನೀಡಬಹುದು.",
      [ch("a", [5, 6, 8]), ch("km", [0.5, 2, 3.5])]),
    T("tku-e5", E,
      "My {hp} HP borewell pump runs on the ESCOM grid connection. I want solar panels on it so I can irrigate and sell the extra power.",
      "ನನ್ನ {hp} HP ಕೊಳವೆಬಾವಿ ಪಂಪ್ ಎಸ್ಕಾಂ ವಿದ್ಯುತ್ ಸಂಪರ್ಕದಲ್ಲಿ ನಡೆಯುತ್ತದೆ. ನೀರಾವರಿ ಮಾಡಿ ಹೆಚ್ಚುವರಿ ವಿದ್ಯುತ್ ಮಾರಲು ಅದಕ್ಕೆ ಸೋಲಾರ್ ಪ್ಯಾನೆಲ್ ಹಾಕಬೇಕು.",
      "Component C solarises existing grid-connected pumps up to 7.5 HP; you can use the power for irrigation and sell the surplus to the DISCOM.",
      "ಘಟಕ-ಸಿ ಈಗಿರುವ 7.5 HP ವರೆಗಿನ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ಗಳನ್ನು ಸೋಲಾರ್ ಮಾಡುತ್ತದೆ; ವಿದ್ಯುತ್ತನ್ನು ನೀರಾವರಿಗೆ ಬಳಸಿ ಹೆಚ್ಚುವರಿಯನ್ನು ಎಸ್ಕಾಂಗೆ ಮಾರಬಹುದು.",
      [ch("hp", [2, 4, 6])]),
    T("tku-n1", N,
      "My {a} acres of barren land are next to the highway, but the nearest sub-station is in the taluk town, {km} km away. I want a solar plant under Component A.",
      "ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನು ಹೆದ್ದಾರಿಯ ಪಕ್ಕದಲ್ಲಿದೆ, ಆದರೆ ಹತ್ತಿರದ ಉಪಕೇಂದ್ರ {km} ಕಿ.ಮೀ. ದೂರದ ತಾಲ್ಲೂಕು ಕೇಂದ್ರದಲ್ಲಿದೆ. ಘಟಕ-ಎ ಯಡಿ ಸೋಲಾರ್ ಘಟಕ ಬೇಕು.",
      "Component A land must be within 5 km of the nearest sub-station; at {km} km your land does not qualify.",
      "ಘಟಕ-ಎ ಜಮೀನು ಹತ್ತಿರದ ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿರಬೇಕು; {km} ಕಿ.ಮೀ. ದೂರದ ನಿಮ್ಮ ಜಮೀನು ಅರ್ಹವಲ್ಲ.",
      [ch("a", [5, 7, 9]), ch("km", [7, 10, 18])]),
    T("tku-n2", N,
      "I want to set up a small {kw} kW grid-connected solar plant on my {a} acres of barren land near the sub-station and sell the power.",
      "ಉಪಕೇಂದ್ರದ ಹತ್ತಿರದ ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನಿನಲ್ಲಿ {kw} kW ಸಣ್ಣ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಸೋಲಾರ್ ಘಟಕ ಹಾಕಿ ವಿದ್ಯುತ್ ಮಾರಬೇಕು.",
      "Component A plants must be between 500 kW and 2 MW; a {kw} kW plant is below the minimum size.",
      "ಘಟಕ-ಎ ಘಟಕಗಳು 500 kW ನಿಂದ 2 MW ವರೆಗೆ ಇರಬೇಕು; {kw} kW ಘಟಕ ಕನಿಷ್ಠ ಗಾತ್ರಕ್ಕಿಂತ ಕಡಿಮೆ.",
      [ch("a", [1.25, 1.75]), ch("kw", [50, 100, 200])]),
    T("tku-n3", N,
      "I own {a} acres of barren land {km} km from a sub-station and want to build a {mw} MW solar plant under Component A.",
      "ಉಪಕೇಂದ್ರದಿಂದ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನು ಇದೆ, ಘಟಕ-ಎ ಯಡಿ {mw} MW ಸೋಲಾರ್ ಘಟಕ ಕಟ್ಟಬೇಕು.",
      "Component A allows plants of 500 kW up to 2 MW only; a {mw} MW plant is above the limit.",
      "ಘಟಕ-ಎ ಯಲ್ಲಿ 500 kW ನಿಂದ 2 MW ವರೆಗಿನ ಘಟಕಗಳಿಗೆ ಮಾತ್ರ ಅವಕಾಶ; {mw} MW ಘಟಕ ಮಿತಿಗಿಂತ ಹೆಚ್ಚು.",
      [ch("a", [15, 20]), ch("km", [1, 3]), ch("mw", [3, 4, 5])]),
    T("tku-n4", N,
      "I want solar panels on the roof of my house in the village to cut my home electricity bill.",
      "ಮನೆಯ ವಿದ್ಯುತ್ ಬಿಲ್ ಕಡಿಮೆ ಮಾಡಲು ಹಳ್ಳಿಯಲ್ಲಿರುವ ನನ್ನ ಮನೆಯ ಚಾವಣಿಯ ಮೇಲೆ ಸೋಲಾರ್ ಪ್ಯಾನೆಲ್ ಹಾಕಬೇಕು.",
      "PM-KUSUM covers farm solar pumps, pump solarisation and solar plants on farmers' land; household rooftop solar is not a PM-KUSUM component.",
      "ಪಿಎಂ-ಕುಸುಮ್ ಕೃಷಿ ಸೋಲಾರ್ ಪಂಪ್, ಪಂಪ್ ಸೋಲಾರೀಕರಣ ಮತ್ತು ರೈತರ ಜಮೀನಿನಲ್ಲಿ ಸೋಲಾರ್ ಘಟಕಗಳಿಗೆ ಮಾತ್ರ; ಮನೆಯ ಚಾವಣಿ ಸೋಲಾರ್ ಪಿಎಂ-ಕುಸುಮ್‌ನ ಘಟಕವಲ್ಲ.",
      [], ask_en="Can I get this under PM-KUSUM?", ask_kn="ಇದು ಪಿಎಂ-ಕುಸುಮ್‌ನಲ್ಲಿ ಸಿಗುತ್ತದೆಯೇ?"),
    T("tku-v1", V,
      "I got a WhatsApp message with a link asking me to pay Rs {fee} to book a PM-KUSUM solar pump for my {a} acres. It says the offer closes today.",
      "ನನ್ನ {a} ಎಕರೆಗೆ ಪಿಎಂ-ಕುಸುಮ್ ಸೋಲಾರ್ ಪಂಪ್ ಬುಕ್ ಮಾಡಲು ರೂ.{fee} ಕಟ್ಟಿ ಎಂದು ಲಿಂಕ್ ಇರುವ ವಾಟ್ಸಾಪ್ ಸಂದೇಶ ಬಂದಿದೆ. ಇಂದೇ ಕೊನೆ ಎನ್ನುತ್ತಿದೆ.",
      "Do not pay: PM-KUSUM is implemented only by the State Government agency, and fake sites ask for fees. Whether you qualify under Component B or C must be checked with the state agency.",
      "ಹಣ ಕಟ್ಟಬೇಡಿ: ಪಿಎಂ-ಕುಸುಮ್ ರಾಜ್ಯ ಸರ್ಕಾರದ ಸಂಸ್ಥೆ ಮೂಲಕ ಮಾತ್ರ ಜಾರಿಯಾಗುತ್ತದೆ, ನಕಲಿ ತಾಣಗಳು ಶುಲ್ಕ ಕೇಳುತ್ತವೆ. ಘಟಕ-ಬಿ ಅಥವಾ ಸಿ ಯಲ್ಲಿ ನಿಮ್ಮ ಅರ್ಹತೆಯನ್ನು ರಾಜ್ಯ ಸಂಸ್ಥೆಯಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು.",
      [ACRES, ch("fee", ["1,500", "2,500", "3,999"])],
      ask_en="Is this genuine, and can I get the pump?", ask_kn="ಇದು ನಿಜವೇ, ನನಗೆ ಪಂಪ್ ಸಿಗುತ್ತಾ?"),
    T("tku-v2", V,
      "I applied for an electricity connection for my farm pump {y} years ago and it is still pending, so I use diesel for now on my {a} acres.",
      "ನನ್ನ ಜಮೀನಿನ ಪಂಪ್‌ಗೆ {y} ವರ್ಷದ ಹಿಂದೆ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಕ್ಕೆ ಅರ್ಜಿ ಹಾಕಿದ್ದೆ, ಇನ್ನೂ ಬಾಕಿ ಇದೆ; ಸದ್ಯಕ್ಕೆ ನನ್ನ {a} ಎಕರೆಗೆ ಡೀಸೆಲ್ ಬಳಸುತ್ತೇನೆ.",
      "Component B is for off-grid farms and Component C for existing grid pumps; with a connection pending, the state agency must decide which one applies to you.",
      "ಘಟಕ-ಬಿ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಜಮೀನಿಗೆ, ಘಟಕ-ಸಿ ಈಗಿರುವ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ಗೆ; ಸಂಪರ್ಕ ಬಾಕಿ ಇರುವುದರಿಂದ ಯಾವುದು ಅನ್ವಯಿಸುತ್ತದೆ ಎಂದು ರಾಜ್ಯ ಸಂಸ್ಥೆ ನಿರ್ಧರಿಸಬೇಕು.",
      [ACRES, ch("y", [2, 3])]),
    T("tku-v3", V,
      "My {hp} HP grid-connected pump's RR number is still in my late father's name. I want to solarise it under PM-KUSUM.",
      "ನನ್ನ {hp} HP ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ನ RR ಸಂಖ್ಯೆ ಇನ್ನೂ ದಿವಂಗತ ತಂದೆಯ ಹೆಸರಿನಲ್ಲಿದೆ. ಪಿಎಂ-ಕುಸುಮ್‌ನಲ್ಲಿ ಅದನ್ನು ಸೋಲಾರ್ ಮಾಡಬೇಕು.",
      "Component C covers existing grid pumps, but the connection in your father's name may need to be transferred first; the state agency must confirm the documents.",
      "ಘಟಕ-ಸಿ ಈಗಿರುವ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ಗಳಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆ, ಆದರೆ ತಂದೆಯ ಹೆಸರಿನ ಸಂಪರ್ಕವನ್ನು ಮೊದಲು ವರ್ಗಾಯಿಸಬೇಕಾಗಬಹುದು; ದಾಖಲೆಗಳನ್ನು ರಾಜ್ಯ ಸಂಸ್ಥೆ ಖಚಿತಪಡಿಸಬೇಕು.",
      [ch("hp", [3, 5])]),
])

# ================================================================== 07 Krishi Bhagya
TPL["krishi-bhagya"] = dict(counts={E: 32, N: 40, V: 16}, templates=[
    T("tkb-e1", E,
      "I have {a} acres of black soil in a single survey number and have never had a farm pond from any scheme. I want a big pond with lining, fencing and a signboard.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಕಪ್ಪು ಮಣ್ಣಿನ ಜಮೀನು ಇದೆ, ಯಾವ ಯೋಜನೆಯಿಂದಲೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ. ಹೊದಿಕೆ, ತಂತಿಬೇಲಿ ಮತ್ತು ಫಲಕದೊಂದಿಗೆ ದೊಡ್ಡ ಹೊಂಡ ಬೇಕು.",
      "You have at least 1 acre in one survey number and no previous farm pond, so you qualify; general farmers get 80% on the pond and lining and 40% on the mandatory fencing.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದೆ ಮತ್ತು ಹಿಂದೆ ಹೊಂಡ ಪಡೆದಿಲ್ಲ, ಆದ್ದರಿಂದ ಅರ್ಹರು; ಸಾಮಾನ್ಯ ವರ್ಗಕ್ಕೆ ಹೊಂಡ ಮತ್ತು ಹೊದಿಕೆಗೆ 80%, ಕಡ್ಡಾಯ ತಂತಿಬೇಲಿಗೆ 40%.",
      [ch("a", [2.25, 3.5, 4.5, 6])]),
    T("tkb-e2", E,
      "I have {a} acres in one survey number. I have never received a farm pond or any pump set from the government. I want the full package with a solar pump.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಇದೆ. ಸರ್ಕಾರದಿಂದ ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಅಥವಾ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದಿಲ್ಲ. ಸೋಲಾರ್ ಪಂಪ್ ಸೇರಿ ಪೂರ್ಣ ಪ್ಯಾಕೇಜ್ ಬೇಕು.",
      "You meet the land rule and have no earlier pond or pump; the pump set (up to 10 HP) is part of the package, and choosing solar adds a Rs 30,000 incentive.",
      "ಜಮೀನಿನ ನಿಯಮ ಪೂರೈಸುತ್ತೀರಿ, ಹಿಂದೆ ಹೊಂಡ ಅಥವಾ ಪಂಪ್ ಪಡೆದಿಲ್ಲ; ಪ್ಯಾಕೇಜ್‌ನಲ್ಲಿ 10 HP ವರೆಗಿನ ಪಂಪ್‌ಸೆಟ್ ಇದೆ, ಸೋಲಾರ್ ಆಯ್ಕೆ ಮಾಡಿದರೆ ರೂ.30,000 ಹೆಚ್ಚುವರಿ ಪ್ರೋತ್ಸಾಹಧನ.",
      [ch("a", [1.25, 2.75, 3.5])]),
    T("tkb-e3", E,
      "My {a} acres in one survey number are in the canal command (achukattu) area, but water comes only some months. I have never got a farm pond.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿರುವ ನನ್ನ {a} ಎಕರೆ ಕಾಲುವೆ ಅಚ್ಚುಕಟ್ಟು ಪ್ರದೇಶದಲ್ಲಿದೆ, ಆದರೆ ಕೆಲವು ತಿಂಗಳು ಮಾತ್ರ ನೀರು ಬರುತ್ತದೆ. ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
      "Krishi Bhagya covers all districts including command areas; with at least 1 acre in one survey number and no previous pond, you qualify.",
      "ಕೃಷಿ ಭಾಗ್ಯ ಅಚ್ಚುಕಟ್ಟು ಪ್ರದೇಶ ಸೇರಿ ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ; ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದ್ದು ಹಿಂದೆ ಹೊಂಡ ಪಡೆದಿಲ್ಲದ ಕಾರಣ ಅರ್ಹರು.",
      [ch("a", [1.75, 2.25, 3.5])]),
    T("tkb-e4", E,
      "I am a {cat} farmer with {a} acres in one survey number and no previous farm pond. I want the pond but would like to skip the fencing to save money.",
      "ನಾನು ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ {a} ಎಕರೆ ಇರುವ {cat_kn} ರೈತ, ಹಿಂದೆ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ. ಹೊಂಡ ಬೇಕು, ಆದರೆ ಹಣ ಉಳಿಸಲು ತಂತಿಬೇಲಿ ಬೇಡ ಅಂತಿದ್ದೇನೆ.",
      "You are eligible (SC/ST: 90% on the pond, 50% on fencing), but GI wire fencing and the signboard are mandatory with every farm pond.",
      "ನೀವು ಅರ್ಹರು (ಪ.ಜಾ/ಪ.ಪಂ: ಹೊಂಡಕ್ಕೆ 90%, ತಂತಿಬೇಲಿಗೆ 50%), ಆದರೆ ಪ್ರತಿ ಕೃಷಿ ಹೊಂಡಕ್ಕೂ GI ತಂತಿಬೇಲಿ ಮತ್ತು ಫಲಕ ಕಡ್ಡಾಯ.",
      [ch("a", [1.25, 2.25, 2.75]), CATS]),
    T("tkb-e5", E,
      "My field is just half an acre of black soil, but water from the surrounding slope drains into it; together the catchment is roughly {c} acres. No farm pond so far.",
      "ನನ್ನ ಹೊಲ ಕೇವಲ ಅರ್ಧ ಎಕರೆ ಕಪ್ಪು ಮಣ್ಣು, ಆದರೆ ಸುತ್ತಲಿನ ಇಳಿಜಾರಿನ ನೀರು ಇದಕ್ಕೇ ಹರಿಯುತ್ತದೆ; ಒಟ್ಟು ಜಲಾನಯನ ಸುಮಾರು {c} ಎಕರೆ. ಇದುವರೆಗೆ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
      "A 0.5-acre farmer qualifies for a small pond when the total catchment is at least 1 acre; on black soil the size is 12x12x3 m.",
      "ಒಟ್ಟು ಜಲಾನಯನ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದ್ದರೆ 0.5 ಎಕರೆ ರೈತರಿಗೆ ಸಣ್ಣ ಹೊಂಡ ಸಿಗುತ್ತದೆ; ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಗಾತ್ರ 12x12x3 ಮೀ.",
      [ch("c", [1.25, 1.75, 2.5])]),
    T("tkb-n1", N,
      "A farm pond was built on my land in {yr} under {dept}. I now want a new one under Krishi Bhagya on my {a} acres.",
      "{yr} ರಲ್ಲಿ {dept_kn} ಅಡಿ ನನ್ನ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ನಿರ್ಮಿಸಲಾಗಿತ್ತು. ಈಗ ನನ್ನ {a} ಎಕರೆಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಹೊಸ ಹೊಂಡ ಬೇಕು.",
      "Farmers who already got a farm pond under any scheme in earlier years, not just Krishi Bhagya, are not eligible.",
      "ಕೃಷಿ ಭಾಗ್ಯ ಮಾತ್ರವಲ್ಲ, ಹಿಂದಿನ ವರ್ಷಗಳಲ್ಲಿ ಯಾವುದೇ ಯೋಜನೆಯಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಪಡೆದ ರೈತರು ಅರ್ಹರಲ್ಲ.",
      [ch("a", [2.25, 3.5, 4.5]), ch("yr", [2012, 2017, 2020, 2022]),
       [{"dept": "a Horticulture Department scheme", "dept_kn": "ತೋಟಗಾರಿಕೆ ಇಲಾಖೆಯ ಯೋಜನೆಯ"},
        {"dept": "a watershed development project", "dept_kn": "ಜಲಾನಯನ ಅಭಿವೃದ್ಧಿ ಯೋಜನೆಯ"},
        {"dept": "a Zilla Panchayat programme", "dept_kn": "ಜಿಲ್ಲಾ ಪಂಚಾಯಿತಿ ಕಾರ್ಯಕ್ರಮದ"}]]),
    T("tkb-n2", N,
      "My Krishi Bhagya farm pond from {yr} has silted up and holds little water now. I want a fresh pond on my {a} acres under the scheme.",
      "{yr} ರ ನನ್ನ ಕೃಷಿ ಭಾಗ್ಯ ಹೊಂಡದಲ್ಲಿ ಹೂಳು ತುಂಬಿ ಈಗ ಕಡಿಮೆ ನೀರು ನಿಲ್ಲುತ್ತದೆ. ಯೋಜನೆಯಡಿ ನನ್ನ {a} ಎಕರೆಗೆ ಹೊಸ ಹೊಂಡ ಬೇಕು.",
      "A farmer who has already received a farm pond in an earlier year is not eligible again, even if the old pond has silted up.",
      "ಹಿಂದಿನ ವರ್ಷದಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಪಡೆದ ರೈತರು, ಹಳೆಯ ಹೊಂಡದಲ್ಲಿ ಹೂಳು ತುಂಬಿದ್ದರೂ, ಮತ್ತೆ ಅರ್ಹರಲ್ಲ.",
      [ch("a", [2.25, 3.5, 4.5]), ch("yr", [2015, 2016, 2017, 2019])]),
    T("tkb-n3", N,
      "I own only {s} acre of land, in one piece, and the area around it is flat with no runoff coming in.",
      "ನನಗೆ ಒಂದೇ ತುಂಡಿನಲ್ಲಿ ಕೇವಲ {s} ಎಕರೆ ಜಮೀನು ಇದೆ, ಸುತ್ತಲೂ ಸಮತಟ್ಟು, ಬೇರೆ ಕಡೆಯಿಂದ ನೀರು ಹರಿದು ಬರುವುದಿಲ್ಲ.",
      "The minimum is 1 acre, or 0.5 acre with a catchment of at least 1 acre; {s} acre with no catchment is below this.",
      "ಕನಿಷ್ಠ 1 ಎಕರೆ, ಅಥವಾ ಕನಿಷ್ಠ 1 ಎಕರೆ ಜಲಾನಯನದೊಂದಿಗೆ 0.5 ಎಕರೆ ಬೇಕು; ಜಲಾನಯನ ಇಲ್ಲದ {s} ಎಕರೆ ಇದಕ್ಕಿಂತ ಕಡಿಮೆ.",
      [ch("s", [0.25, 0.3, 0.4])]),
    T("tkb-n4", N,
      "I received a solar pump under PM-KUSUM {y} years ago. Now I am applying for Krishi Bhagya and want its pump set component too.",
      "{y} ವರ್ಷದ ಹಿಂದೆ ಪಿಎಂ-ಕುಸುಮ್‌ನಲ್ಲಿ ಸೋಲಾರ್ ಪಂಪ್ ಪಡೆದಿದ್ದೇನೆ. ಈಗ ಕೃಷಿ ಭಾಗ್ಯಕ್ಕೆ ಅರ್ಜಿ ಹಾಕುತ್ತಿದ್ದೇನೆ, ಅದರ ಪಂಪ್‌ಸೆಟ್ ಘಟಕವೂ ಬೇಕು.",
      "Farmers who already got a diesel, petrol or solar pump set under another department's scheme are not given a pump set again under Krishi Bhagya.",
      "ಬೇರೆ ಇಲಾಖೆಯ ಯೋಜನೆಯಲ್ಲಿ ಡೀಸೆಲ್, ಪೆಟ್ರೋಲ್ ಅಥವಾ ಸೋಲಾರ್ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದ ರೈತರಿಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಮತ್ತೆ ಪಂಪ್‌ಸೆಟ್ ಕೊಡುವುದಿಲ್ಲ.",
      [ch("y", [2, 3])],
      ask_en="Will I get the pump set under Krishi Bhagya?", ask_kn="ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ನನಗೆ ಪಂಪ್‌ಸೆಟ್ ಸಿಗುತ್ತದೆಯೇ?"),
    T("tkb-n5", N,
      "I got subsidised sprinklers on this land under PDMC {y} years ago. Now I want the micro-irrigation component of Krishi Bhagya for the same land.",
      "{y} ವರ್ಷಗಳ ಹಿಂದೆ PDMC ಯಡಿ ಈ ಜಮೀನಿಗೆ ಸಹಾಯಧನದಲ್ಲಿ ತುಂತುರು ನೀರಾವರಿ ಪಡೆದಿದ್ದೆ. ಈಗ ಅದೇ ಜಮೀನಿಗೆ ಕೃಷಿ ಭಾಗ್ಯದ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ ಘಟಕ ಬೇಕು.",
      "Micro irrigation in Krishi Bhagya comes through PM-RKVY-PDMC, which allows subsidy on the same land only once every 7 years.",
      "ಕೃಷಿ ಭಾಗ್ಯದ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ PM-RKVY-PDMC ಮೂಲಕ ಬರುತ್ತದೆ, ಅದರಲ್ಲಿ ಒಂದೇ ಜಮೀನಿಗೆ 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಮಾತ್ರ ಸಹಾಯಧನ.",
      [ch("y", [2, 4, 5])],
      ask_en="Can I get the micro-irrigation part again?", ask_kn="ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ ಭಾಗ ಮತ್ತೆ ಸಿಗುತ್ತದೆಯೇ?"),
    T("tkb-n6", N,
      "I live in a Karnataka border village, but my {a} acres of farmland are across the border in Andhra Pradesh.",
      "ನಾನು ಕರ್ನಾಟಕದ ಗಡಿ ಹಳ್ಳಿಯಲ್ಲಿ ವಾಸಿಸುತ್ತೇನೆ, ಆದರೆ ನನ್ನ {a} ಎಕರೆ ಕೃಷಿ ಜಮೀನು ಗಡಿಯಾಚೆ ಆಂಧ್ರಪ್ರದೇಶದಲ್ಲಿದೆ.",
      "Krishi Bhagya is a Karnataka scheme for farmland in Karnataka's districts; land in Andhra Pradesh is not covered.",
      "ಕೃಷಿ ಭಾಗ್ಯ ಕರ್ನಾಟಕದ ಜಿಲ್ಲೆಗಳಲ್ಲಿರುವ ಕೃಷಿ ಜಮೀನಿಗೆ ಮಾತ್ರ; ಆಂಧ್ರಪ್ರದೇಶದ ಜಮೀನು ಒಳಪಡುವುದಿಲ್ಲ.",
      [ACRES], intro="plain"),
    T("tkb-v1", V,
      "I applied for a farm pond at the RSK last year for my {a} acres in one survey number, but I haven't been selected yet.",
      "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿರುವ ನನ್ನ {a} ಎಕರೆಗೆ ಕಳೆದ ವರ್ಷ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಕೃಷಿ ಹೊಂಡಕ್ಕೆ ಅರ್ಜಿ ಹಾಕಿದ್ದೆ, ಇನ್ನೂ ಆಯ್ಕೆ ಆಗಿಲ್ಲ.",
      "Selection is by seniority within the available grant, followed by a field pre-inspection; check your position on the K-KISAN waiting list at the RSK.",
      "ಲಭ್ಯ ಅನುದಾನದೊಳಗೆ ಜೇಷ್ಠತೆಯ ಆಧಾರದ ಮೇಲೆ ಆಯ್ಕೆ, ನಂತರ ಕ್ಷೇತ್ರ ಪೂರ್ವ ಪರಿಶೀಲನೆ; K-KISAN ಕಾಯುವ ಪಟ್ಟಿಯಲ್ಲಿ ನಿಮ್ಮ ಸ್ಥಾನವನ್ನು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
      [ACRES], ask_en="Will I get it this year?", ask_kn="ಈ ವರ್ಷ ನನಗೆ ಸಿಗುತ್ತಾ?"),
    T("tkb-v2", V,
      "My {a} acres are in two survey numbers with a cart track running between them. I'm not sure whether that counts as one place.",
      "ನನ್ನ {a} ಎಕರೆ ಎರಡು ಸರ್ವೆ ನಂಬರ್‌ಗಳಲ್ಲಿದೆ, ಮಧ್ಯದಲ್ಲಿ ಒಂದು ಬಂಡಿ ದಾರಿ ಹಾದುಹೋಗುತ್ತದೆ. ಇದು ಒಂದೇ ಕಡೆ ಎಂದು ಪರಿಗಣಿಸುತ್ತಾರೋ ಗೊತ್ತಿಲ್ಲ.",
      "Land across more than one survey number counts only if it is in one contiguous place; the field pre-inspection must decide.",
      "ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಸರ್ವೆ ನಂಬರ್‌ನ ಜಮೀನು ಒಂದೇ ಕಡೆ ಇದ್ದರೆ ಮಾತ್ರ ಪರಿಗಣನೆ; ಕ್ಷೇತ್ರ ಪೂರ್ವ ಪರಿಶೀಲನೆಯಲ್ಲಿ ನಿರ್ಧಾರವಾಗಬೇಕು.",
      [ch("a", [1.1, 1.25, 1.4])]),
    T("tkb-v3", V,
      "There is an old diesel pump on my farm that my uncle arranged; I don't know whether it came from a government scheme or was bought privately. I want the Krishi Bhagya pump set for my {a} acres.",
      "ನನ್ನ ಜಮೀನಿನಲ್ಲಿ ಚಿಕ್ಕಪ್ಪ ತಂದ ಹಳೆಯ ಡೀಸೆಲ್ ಪಂಪ್ ಇದೆ; ಅದು ಸರ್ಕಾರಿ ಯೋಜನೆಯಿಂದ ಬಂತೋ ಖಾಸಗಿಯಾಗಿ ಖರೀದಿಸಿದ್ದೋ ಗೊತ್ತಿಲ್ಲ. ನನ್ನ {a} ಎಕರೆಗೆ ಕೃಷಿ ಭಾಗ್ಯದ ಪಂಪ್‌ಸೆಟ್ ಬೇಕು.",
      "A pump set is not given again if one was received under another department's scheme; this must be checked in the department records.",
      "ಬೇರೆ ಇಲಾಖೆಯ ಯೋಜನೆಯಲ್ಲಿ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದಿದ್ದರೆ ಮತ್ತೆ ಕೊಡುವುದಿಲ್ಲ; ಇಲಾಖೆಯ ದಾಖಲೆಗಳಲ್ಲಿ ಇದನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
      [ACRES]),
])

# ================================================================== 08 Raitha Siri
RS_EN = "but no Raitha Siri guidelines newer than 2024-25 have been published, so confirm at the RSK that the incentive is running this year."
RS_KN = "ಆದರೆ 2024-25 ಕ್ಕಿಂತ ಹೊಸ ರೈತಸಿರಿ ಮಾರ್ಗಸೂಚಿ ಪ್ರಕಟವಾಗಿಲ್ಲ, ಈ ವರ್ಷ ಪ್ರೋತ್ಸಾಹಧನ ಜಾರಿಯಲ್ಲಿದೆಯೇ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."
TPL["raitha-siri"] = dict(counts={E: 0, N: 28, V: 40}, templates=[
    T("trs-n1", N,
      "This season I grew {bad} on {ha} hectares and it is entered in the crop survey.",
      "ಈ ಹಂಗಾಮಿನಲ್ಲಿ {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {bad_kn} ಬೆಳೆದಿದ್ದೇನೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ನಮೂದಾಗಿದೆ.",
      "The incentive (2024-25 guidelines) is only for six millets: barnyard, foxtail, kodo, browntop, little and proso; {bad} is not one of them.",
      "ಪ್ರೋತ್ಸಾಹಧನ (2024-25 ಮಾರ್ಗಸೂಚಿ) ಆರು ಸಿರಿಧಾನ್ಯಗಳಿಗೆ ಮಾತ್ರ: ಊದಲು, ನವಣೆ, ಹಾರಕ, ಕೊರಲೆ, ಸಾಮೆ, ಬರಗು; {bad_kn} ಇವುಗಳಲ್ಲಿ ಇಲ್ಲ.",
      [ch("ha", [0.75, 1.25, 1.8]),
       [{"bad": "paddy", "bad_kn": "ಭತ್ತ"}, {"bad": "groundnut", "bad_kn": "ಶೇಂಗಾ"},
        {"bad": "sunflower", "bad_kn": "ಸೂರ್ಯಕಾಂತಿ"}, {"bad": "finger millet (ragi)", "bad_kn": "ರಾಗಿ"},
        {"bad": "pearl millet (sajje)", "bad_kn": "ಸಜ್ಜೆ"}]]),
    T("trs-n2", N,
      "The agriculture department gave me free seeds and inputs for a millet demonstration plot under the FNS programme this year. I grow {mil} on {ha} hectares.",
      "ಈ ವರ್ಷ FNS ಕಾರ್ಯಕ್ರಮದಡಿ ಸಿರಿಧಾನ್ಯ ಪ್ರಾತ್ಯಕ್ಷಿಕೆ ತಾಕಿಗೆ ಕೃಷಿ ಇಲಾಖೆ ನನಗೆ ಉಚಿತ ಬೀಜ ಮತ್ತು ಪರಿಕರ ಕೊಟ್ಟಿದೆ. ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆಯುತ್ತೇನೆ.",
      "Farmers who received a millet demonstration under the Food and Nutrition Security (FNS) scheme are excluded from the Raitha Siri incentive.",
      "ಆಹಾರ ಮತ್ತು ಪೌಷ್ಟಿಕ ಭದ್ರತೆ (FNS) ಯೋಜನೆಯಡಿ ಸಿರಿಧಾನ್ಯ ಪ್ರಾತ್ಯಕ್ಷಿಕೆ ಪಡೆದ ರೈತರು ರೈತಸಿರಿ ಪ್ರೋತ್ಸಾಹಧನಕ್ಕೆ ಅರ್ಹರಲ್ಲ.",
      [ch("ha", [0.75, 1.25]), MILLETS]),
    T("trs-n3", N,
      "I don't farm; I run a millet processing unit and buy {mil} from farmers.",
      "ನಾನು ಕೃಷಿ ಮಾಡುವುದಿಲ್ಲ; ಸಿರಿಧಾನ್ಯ ಸಂಸ್ಕರಣಾ ಘಟಕ ನಡೆಸುತ್ತೇನೆ, ರೈತರಿಂದ {mil_kn} ಖರೀದಿಸುತ್ತೇನೆ.",
      "The incentive is paid to farmers who grow eligible millets recorded in the crop survey; a processor or buyer who does not grow the crop is not covered.",
      "ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾದ ಅರ್ಹ ಸಿರಿಧಾನ್ಯ ಬೆಳೆಯುವ ರೈತರಿಗೆ ಮಾತ್ರ ಪ್ರೋತ್ಸಾಹಧನ; ಬೆಳೆ ಬೆಳೆಯದ ಸಂಸ್ಕರಣೆದಾರರು ಅಥವಾ ಖರೀದಿದಾರರು ಒಳಪಡುವುದಿಲ್ಲ.",
      [MILLETS], ask_en="Does the Raitha Siri incentive apply to me?", ask_kn="ರೈತಸಿರಿ ಪ್ರೋತ್ಸಾಹಧನ ನನಗೂ ಅನ್ವಯವಾಗುತ್ತಾ?",
      intro="plain"),
    T("trs-v1", V,
      "The village Private Resident (PR) entered my {mil} crop on {ha} hectares in the crop survey this season.",
      "ಈ ಹಂಗಾಮಿನಲ್ಲಿ ಹಳ್ಳಿಯ ಖಾಸಗಿ ನಿವಾಸಿ (PR) ನನ್ನ {ha} ಹೆಕ್ಟೇರ್ {mil_kn} ಬೆಳೆಯನ್ನು ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ನಮೂದಿಸಿದ್ದಾರೆ.",
      "Under the 2024-25 rules you would qualify (eligible millet, crop survey entry; Rs 10,000/ha up to 2 ha), " + RS_EN,
      "2024-25 ರ ನಿಯಮದಂತೆ ನೀವು ಅರ್ಹರಾಗುತ್ತೀರಿ (ಅರ್ಹ ಸಿರಿಧಾನ್ಯ, ಬೆಳೆ ಸಮೀಕ್ಷೆ ನಮೂದು; ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000, 2 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ), " + RS_KN,
      [ch("ha", [0.75, 1.25, 1.8]), MILLETS]),
    T("trs-v2", V,
      "I grow {new} on {ha} hectares, recorded in the crop survey. I read that it was added to Raitha Siri some years ago.",
      "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {new_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಕೆಲವು ವರ್ಷಗಳ ಹಿಂದೆ ಇದನ್ನು ರೈತಸಿರಿಗೆ ಸೇರಿಸಿದ್ದಾರೆ ಎಂದು ಓದಿದ್ದೆ.",
      "Although {new} was added in 2020-21, the 2024-25 guidelines list only six millets and no newer guidelines are published; check with the RSK whether {new} qualifies this year.",
      "{new_kn} ಅನ್ನು 2020-21 ರಲ್ಲಿ ಸೇರಿಸಲಾಗಿತ್ತು, ಆದರೆ 2024-25 ಮಾರ್ಗಸೂಚಿಯಲ್ಲಿ ಆರು ಸಿರಿಧಾನ್ಯಗಳು ಮಾತ್ರ ಇವೆ ಮತ್ತು ಹೊಸ ಮಾರ್ಗಸೂಚಿ ಪ್ರಕಟವಾಗಿಲ್ಲ; ಈ ವರ್ಷ {new_kn} ಅರ್ಹವೇ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
      [ch("ha", [0.75, 1.25]), [{"new": "chia", "new_kn": "ಚಿಯಾ"}, {"new": "quinoa", "new_kn": "ಕ್ವಿನೋವಾ"}]]),
    T("trs-v3", V,
      "I have {mil} on {ha} hectares this season, all entered in the crop survey.",
      "ಈ ಹಂಗಾಮಿನಲ್ಲಿ {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಇದೆ, ಎಲ್ಲವೂ ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ನಮೂದಾಗಿದೆ.",
      "The 2024-25 rules pay Rs 10,000 per hectare for at most 2 hectares (maximum Rs 20,000), " + RS_EN,
      "2024-25 ರ ನಿಯಮದಂತೆ ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000, ಗರಿಷ್ಠ 2 ಹೆಕ್ಟೇರ್‌ಗೆ (ಗರಿಷ್ಠ ರೂ.20,000), " + RS_KN,
      [ch("ha", [2.5, 3.5, 5]), MILLETS],
      ask_en="How much Raitha Siri incentive will I get?", ask_kn="ರೈತಸಿರಿ ಪ್ರೋತ್ಸಾಹಧನ ಎಷ್ಟು ಸಿಗುತ್ತದೆ?"),
    T("trs-v4", V,
      "I grew foxtail millet (navane) together with little millet (saame) on {ha} hectares, and both are recorded in the crop survey.",
      "{ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ ನವಣೆ ಮತ್ತು ಸಾಮೆ ಒಟ್ಟಿಗೆ ಬೆಳೆದಿದ್ದೇನೆ, ಎರಡೂ ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿವೆ.",
      "Both are eligible millets under the 2024-25 rules (Rs 10,000/ha up to 2 ha), " + RS_EN,
      "2024-25 ರ ನಿಯಮದಂತೆ ಎರಡೂ ಅರ್ಹ ಸಿರಿಧಾನ್ಯಗಳು (ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000, 2 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ), " + RS_KN,
      [ch("ha", [1.2, 1.5, 1.8])]),
    T("trs-v5", V,
      "I grew {mil} in 2023-24 and it was in the crop survey, but I still haven't received the Raitha Siri money for that year.",
      "2023-24 ರಲ್ಲಿ {mil_kn} ಬೆಳೆದಿದ್ದೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲೂ ಇತ್ತು, ಆದರೆ ಆ ವರ್ಷದ ರೈತಸಿರಿ ಹಣ ಇನ್ನೂ ಬಂದಿಲ್ಲ.",
      "The 2024-25 guidelines gave first priority to paying farmers still owed the 2023-24 incentive; check your payment status with the RSK using your FRUITS ID.",
      "2024-25 ರ ಮಾರ್ಗಸೂಚಿಯಲ್ಲಿ 2023-24 ರ ಬಾಕಿ ಪ್ರೋತ್ಸಾಹಧನ ಪಾವತಿಗೆ ಮೊದಲ ಆದ್ಯತೆ ನೀಡಲಾಗಿತ್ತು; ನಿಮ್ಮ FRUITS ID ಬಳಸಿ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪಾವತಿ ಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಿ.",
      [MILLETS], ask_en="Will I still get it?", ask_kn="ಅದು ಈಗಲೂ ಸಿಗುತ್ತದೆಯೇ?"),
])


# ------------------------------------------------------------------ build
def fmt(v):
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else str(v)
    return str(v)


def pick_intro(lang, mode, has_age_fill):
    pool = INTRO_EN if lang == "en" else INTRO_KN
    if mode == "plain":
        idx = list(PLAIN)
    elif mode == "age":
        idx = [i for i, (_, _, a) in enumerate(pool) if a]
    else:
        idx = list(range(len(pool)))
    return pool[rng.choice(idx)][0]


def build(sid, tpl, lang):
    g = GOLD_SCHEMES[sid]
    name, name_kn = rng.choice(NAMES)
    dist, dist_kn = rng.choice(DISTS)
    f = {"name": name, "name_kn": name_kn, "dist": dist, "dist_kn": dist_kn,
         "age": rng.randint(27, 62)}
    for group in tpl["fill"]:
        f.update(rng.choice(group))
    f = {k: fmt(v) for k, v in f.items()}
    intro = pick_intro(lang, tpl["intro"], "age" in f)
    aliases = ALIAS[sid][0 if lang == "en" else 1]
    s = rng.choice(aliases)
    if lang == "en":
        facts, reason = tpl["en"].format(**f), tpl["ren"].format(**f)
        ask = tpl["ask_en"] or rng.choice(ASK_EN).format(s=s)
        docs, apply_at, note = g["docs_en"], g["apply_en"], g["note_en"]
    else:
        facts, reason = tpl["kn"].format(**f), tpl["rkn"].format(**f)
        ask = tpl["ask_kn"] or rng.choice(ASK_KN).format(s=s)
        docs, apply_at, note = g["docs_kn"], g["apply_kn"], g["note_kn"]
    intro = intro.format(**f)
    question = " ".join(p for p in (intro, facts, ask) if p)
    st = tpl["status"]
    answer = "\n".join([
        f"SCHEME (ಯೋಜನೆ): {g['name']} ({g['name_kn']})",
        f"STATUS (ಅರ್ಹತೆ): {st} ({STATUS_KN[st]})",
        f"REASON (ಕಾರಣ): {reason}",
        f"DOCUMENTS (ದಾಖಲೆಗಳು): {docs}",
        f"APPLY AT (ಅರ್ಜಿ ಎಲ್ಲಿ ಸಲ್ಲಿಸಬೇಕು): {apply_at}",
        "---",
        f"NOTE (ಸೂಚನೆ): {note}",
    ])
    return {"scheme_id": sid, "scheme": g["name"], "lang": lang, "status": st,
            "prompt": question, "completion": answer, "reason": reason,
            "template_id": tpl["tid"], "rule_source": f"sources/{g['src']}"}


def main():
    rows, seen = [], set()
    for sid in ORDER:
        spec = TPL[sid]
        plan = []
        for st, n in spec["counts"].items():
            tpls = [t for t in spec["templates"] if t["status"] == st]
            assert n == 0 or tpls, (sid, st)
            pool = []
            while len(pool) < n:
                batch = tpls[:]
                rng.shuffle(batch)
                pool.extend(batch)
            plan.extend(pool[:n])
        rng.shuffle(plan)
        for i, tpl in enumerate(plan):
            lang = "kn" if (i % 20) < 11 else "en"      # ~55% Kannada
            for _ in range(50):                            # retry until the question is unique
                r = build(sid, tpl, lang)
                if r["prompt"] not in seen:
                    break
            else:
                raise RuntimeError(f"could not make a unique question for {tpl['tid']}")
            seen.add(r["prompt"])
            rows.append(r)

    for i, r in enumerate(rows, 1):
        r["id"] = f"train-{i:04d}"

    with open(HERE / "train_seed.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(HERE / "train_seed.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "prompt", "completion", "scheme_id", "lang", "status", "template_id"])
        for r in rows:
            w.writerow([r["id"], r["prompt"], r["completion"], r["scheme_id"], r["lang"],
                        r["status"], r["template_id"]])

    print("total rows:", len(rows))
    tot = Counter(r["status"] for r in rows)
    for st in (E, N, V):
        print(f"  {st:<19} {tot[st]:>4}  ({tot[st] / len(rows):.0%})")
    print("languages:", dict(Counter(r["lang"] for r in rows)))
    print("templates:", len({r["template_id"] for r in rows}))
    print(f"\n{'scheme':<16}{'E':>4}{'N':>4}{'V':>4}{'kn':>5}")
    for sid in ORDER:
        cc = Counter(r["status"] for r in rows if r["scheme_id"] == sid)
        kn = sum(1 for r in rows if r["scheme_id"] == sid and r["lang"] == "kn")
        print(f"{sid:<16}{cc[E]:>4}{cc[N]:>4}{cc[V]:>4}{kn:>5}")


if __name__ == "__main__":
    main()
