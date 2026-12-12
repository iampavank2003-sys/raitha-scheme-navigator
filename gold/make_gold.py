"""
Raitha Scheme Navigator - GOLD TEST SET generator.

Builds 200 farmer questions (25 per scheme, ~half English / half Kannada) with the
correct answer, using ONLY the official rules saved in ../sources/*.md.

!! This file's output is the held-out TEST set. Never upload it to Adaption,
!! never mix it into training data, never show it to AutoScientist.

Run:  python make_gold.py
Out:  gold_test.jsonl  (full records incl. gold answer in the locked format)
      gold_review.csv  (open in Excel / Google Sheets; 40 rows marked for human review)
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

SEED = 20261208
rng = random.Random(SEED)
OUT = Path(__file__).parent

STATUS_KN = {
    "ELIGIBLE": "ಅರ್ಹರು",
    "NOT ELIGIBLE": "ಅರ್ಹರಲ್ಲ",
    "NEEDS VERIFICATION": "ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
}
E, N, V = "ELIGIBLE", "NOT ELIGIBLE", "NEEDS VERIFICATION"

NAMES = [("Ramesh", "ರಮೇಶ್"), ("Lakshmamma", "ಲಕ್ಷ್ಮಮ್ಮ"), ("Basavaraj", "ಬಸವರಾಜ್"),
         ("Manjunath", "ಮಂಜುನಾಥ್"), ("Shivappa", "ಶಿವಪ್ಪ"), ("Gowramma", "ಗೌರಮ್ಮ"),
         ("Nagaraj", "ನಾಗರಾಜ್"), ("Savitha", "ಸವಿತಾ"), ("Hanumanthappa", "ಹನುಮಂತಪ್ಪ"),
         ("Kavitha", "ಕವಿತಾ"), ("Siddappa", "ಸಿದ್ದಪ್ಪ"), ("Renuka", "ರೇಣುಕಾ"),
         ("Mallikarjun", "ಮಲ್ಲಿಕಾರ್ಜುನ್"), ("Yallamma", "ಯಲ್ಲಮ್ಮ"), ("Prakash", "ಪ್ರಕಾಶ್"),
         ("Shantha", "ಶಾಂತಾ")]
DISTS = [("Tumakuru", "ತುಮಕೂರು"), ("Mandya", "ಮಂಡ್ಯ"), ("Kalaburagi", "ಕಲಬುರಗಿ"),
         ("Vijayapura", "ವಿಜಯಪುರ"), ("Chitradurga", "ಚಿತ್ರದುರ್ಗ"), ("Hassan", "ಹಾಸನ"),
         ("Raichur", "ರಾಯಚೂರು"), ("Belagavi", "ಬೆಳಗಾವಿ"), ("Kolar", "ಕೋಲಾರ"),
         ("Davanagere", "ದಾವಣಗೆರೆ"), ("Haveri", "ಹಾವೇರಿ"), ("Chikkaballapura", "ಚಿಕ್ಕಬಳ್ಳಾಪುರ"),
         ("Koppal", "ಕೊಪ್ಪಳ"), ("Bidar", "ಬೀದರ್"), ("Gadag", "ಗದಗ"), ("Mysuru", "ಮೈಸೂರು")]

INTRO_EN = ["I am {name}, {age} years old, from {dist} district.",
            "My name is {name}, I am {age}, from a village in {dist}.",
            "{name} here, age {age}, {dist} district.",
            "I am a farmer from {dist}, {age} years old."]
INTRO_KN = ["ನನ್ನ ಹೆಸರು {name_kn}, ವಯಸ್ಸು {age}, ನಮ್ಮ ಊರು {dist_kn} ಜಿಲ್ಲೆ.",
            "ನಾನು {name_kn}, {dist_kn} ಜಿಲ್ಲೆಯ ರೈತ. ವಯಸ್ಸು {age} ವರ್ಷ.",
            "ನಮಸ್ಕಾರ, ನಾನು {dist_kn} ಜಿಲ್ಲೆಯಿಂದ {name_kn}, {age} ವರ್ಷ.",
            "{dist_kn} ಜಿಲ್ಲೆಯ ಒಂದು ಹಳ್ಳಿಯ ರೈತ ನಾನು, ವಯಸ್ಸು {age}."]
ASK_EN = ["Am I eligible for {s}?", "Can I get {s}?", "Will I get the {s} benefit?",
          "Please tell me if I qualify for {s}.", "Can I apply for {s}?"]
ASK_KN = ["ನಾನು {s} ಯೋಜನೆಗೆ ಅರ್ಹತೆ ಹೊಂದಿದ್ದೇನೆಯೇ?", "ನನಗೆ {s} ಯೋಜನೆಯ ಲಾಭ ಸಿಗುತ್ತದೆಯೇ?",
          "{s} ಯೋಜನೆಗೆ ನಾನು ಅರ್ಜಿ ಹಾಕಬಹುದಾ?", "ದಯವಿಟ್ಟು ತಿಳಿಸಿ, {s} ಯೋಜನೆ ನನಗೆ ಸಿಗುತ್ತಾ?"]


def ch(key, vals):
    return [{key: v} for v in vals]


def T(tid, status, en, kn, ren, rkn, fill=(), ask_en=None, ask_kn=None):
    return dict(tid=tid, status=status, en=en, kn=kn, ren=ren, rkn=rkn,
                fill=list(fill), ask_en=ask_en, ask_kn=ask_kn)


ACRES = ch("a", [1, 1.5, 2, 2.5, 3, 4, 5])
CROPS_K = [  # crop + season, for insurance
    {"crop": "paddy", "crop_kn": "ಭತ್ತ", "season": "Kharif", "season_kn": "ಮುಂಗಾರು"},
    {"crop": "maize", "crop_kn": "ಮೆಕ್ಕೆಜೋಳ", "season": "Kharif", "season_kn": "ಮುಂಗಾರು"},
    {"crop": "red gram (tur)", "crop_kn": "ತೊಗರಿ", "season": "Kharif", "season_kn": "ಮುಂಗಾರು"},
    {"crop": "Bengal gram", "crop_kn": "ಕಡಲೆ", "season": "Rabi", "season_kn": "ಹಿಂಗಾರು"},
    {"crop": "rabi jowar", "crop_kn": "ಹಿಂಗಾರು ಜೋಳ", "season": "Rabi", "season_kn": "ಹಿಂಗಾರು"},
]
HORTI = [{"crop": c, "crop_kn": k} for c, k in
         [("arecanut", "ಅಡಿಕೆ"), ("banana", "ಬಾಳೆ"), ("sugarcane", "ಕಬ್ಬು"),
          ("coconut", "ತೆಂಗು"), ("pomegranate", "ದಾಳಿಂಬೆ")]]
MILLETS = [{"mil": m, "mil_kn": k} for m, k in
           [("foxtail millet (navane)", "ನವಣೆ"), ("little millet (saame)", "ಸಾಮೆ"),
            ("kodo millet (haraka)", "ಹಾರಕ"), ("browntop millet (korale)", "ಕೊರಲೆ"),
            ("proso millet (baragu)", "ಬರಗು"), ("barnyard millet (oodalu)", "ಊದಲು")]]

GEN_NOTE_EN = "Confirm current amounts and dates at your Raitha Samparka Kendra."
GEN_NOTE_KN = "ಪ್ರಸ್ತುತ ಮೊತ್ತ ಮತ್ತು ದಿನಾಂಕಗಳನ್ನು ನಿಮ್ಮ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."

SCHEMES = {}

# ---------------------------------------------------------------- 01 PM-KISAN
SCHEMES["pm-kisan"] = dict(
    name="PM-KISAN", name_kn="ಪಿಎಂ-ಕಿಸಾನ್", src="01_pm-kisan.md",
    docs_en="Aadhaar, RTC/Pahani (land record in your name), savings bank account",
    docs_kn="ಆಧಾರ್, ಪಹಣಿ/RTC (ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಜಮೀನು ದಾಖಲೆ), ಉಳಿತಾಯ ಬ್ಯಾಂಕ್ ಖಾತೆ",
    apply_en="pmkisan.gov.in (New Farmer Registration) or nearest CSC / Raitha Samparka Kendra",
    apply_kn="pmkisan.gov.in (ಹೊಸ ರೈತ ನೋಂದಣಿ) ಅಥವಾ ಹತ್ತಿರದ CSC / ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ",
    note_en=GEN_NOTE_EN, note_kn=GEN_NOTE_KN,
    counts={E: 8, N: 12, V: 5},
    templates=[
        T("pk-e1", E, "I own {a} acres of dry land in my own name. Our family only does farming and nobody pays income tax.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಒಣ ಜಮೀನು ಇದೆ. ನಮ್ಮ ಕುಟುಂಬ ಕೃಷಿ ಮಾತ್ರ ಮಾಡುತ್ತದೆ, ಯಾರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
          "You have cultivable land in your own name and no exclusion applies (no income tax, no government job, no registered professional).",
          "ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಸಾಗುವಳಿ ಜಮೀನು ಇದೆ ಮತ್ತು ಯಾವುದೇ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ (ಆದಾಯ ತೆರಿಗೆ, ಸರ್ಕಾರಿ ನೌಕರಿ, ನೋಂದಾಯಿತ ವೃತ್ತಿಪರ ಯಾವುದೂ ಇಲ್ಲ).",
          [ACRES]),
        T("pk-e2", E, "I have {a} acres of irrigated land in my name and grow sugarcane. I heard PM-KISAN is only for small farmers. Nobody in my family is a government employee or a tax payer.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ನೀರಾವರಿ ಜಮೀನು ಇದೆ, ಕಬ್ಬು ಬೆಳೆಯುತ್ತೇನೆ. ಪಿಎಂ-ಕಿಸಾನ್ ಸಣ್ಣ ರೈತರಿಗೆ ಮಾತ್ರ ಅಂತ ಕೇಳಿದ್ದೇನೆ. ಕುಟುಂಬದಲ್ಲಿ ಯಾರೂ ಸರ್ಕಾರಿ ನೌಕರರಲ್ಲ, ತೆರಿಗೆ ಕಟ್ಟುವವರೂ ಇಲ್ಲ.",
          "PM-KISAN covers all landholding farmer families irrespective of land size, and no exclusion applies to you.",
          "ಜಮೀನಿನ ಗಾತ್ರ ಏನೇ ಇರಲಿ, ಜಮೀನು ಹೊಂದಿರುವ ಎಲ್ಲಾ ರೈತ ಕುಟುಂಬಗಳಿಗೆ ಪಿಎಂ-ಕಿಸಾನ್ ಅನ್ವಯಿಸುತ್ತದೆ; ನಿಮಗೆ ಯಾವುದೇ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ.",
          [ch("a", [8, 10, 12, 15])]),
        T("pk-e3", E, "I have {a} acres in my name. I retired as a Group D attender from the government hospital and get a pension of Rs {p} per month. I do not pay income tax.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಜಮೀನು ಇದೆ. ಸರ್ಕಾರಿ ಆಸ್ಪತ್ರೆಯಲ್ಲಿ ಗ್ರೂಪ್ ಡಿ ಅಟೆಂಡರ್ ಹುದ್ದೆಯಿಂದ ನಿವೃತ್ತಿ ಹೊಂದಿದ್ದೇನೆ, ತಿಂಗಳಿಗೆ ರೂ.{p} ಪಿಂಚಣಿ ಬರುತ್ತದೆ. ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
          "Retired Multi Tasking Staff / Class IV / Group D employees are kept out of the exclusion list, so your pension does not disqualify you.",
          "ನಿವೃತ್ತ ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ನೌಕರರಿಗೆ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ, ಆದ್ದರಿಂದ ನಿಮ್ಮ ಪಿಂಚಣಿ ಅಡ್ಡಿಯಾಗುವುದಿಲ್ಲ.",
          [ACRES, ch("p", [6000, 8500, 12000]), ch("age", [61, 64, 68])]),
        T("pk-e4", E, "My {a} acres are in my name. My spouse works as a Group D peon in the taluk office. Nobody in the family pays income tax.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಜಮೀನು ಇದೆ. ನನ್ನ ಮನೆಯವರು ತಾಲ್ಲೂಕು ಕಚೇರಿಯಲ್ಲಿ ಗ್ರೂಪ್ ಡಿ ಜವಾನರಾಗಿ ಕೆಲಸ ಮಾಡುತ್ತಾರೆ. ಕುಟುಂಬದಲ್ಲಿ ಯಾರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
          "Government employees in Multi Tasking Staff / Class IV / Group D posts do not make the family ineligible; you have land in your name, so you are eligible.",
          "ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹುದ್ದೆಯ ಸರ್ಕಾರಿ ನೌಕರರಿದ್ದರೆ ಕುಟುಂಬ ಅನರ್ಹವಾಗುವುದಿಲ್ಲ; ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಜಮೀನು ಇರುವುದರಿಂದ ನೀವು ಅರ್ಹರು.",
          [ACRES]),
        T("pk-e5", E, "After my father passed away, the {a} acres were transferred to my name and the RTC now shows my name. I grow ragi. No one in the family has a government job or pays income tax.",
          "ತಂದೆಯ ನಿಧನದ ನಂತರ {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿಗೆ ಖಾತೆ ಬದಲಾವಣೆ ಆಗಿದೆ, ಈಗ ಪಹಣಿಯಲ್ಲಿ ನನ್ನ ಹೆಸರು ಇದೆ. ರಾಗಿ ಬೆಳೆಯುತ್ತೇನೆ. ಕುಟುಂಬದಲ್ಲಿ ಯಾರಿಗೂ ಸರ್ಕಾರಿ ನೌಕರಿ ಇಲ್ಲ, ಯಾರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟುವುದಿಲ್ಲ.",
          "The land is now recorded in your name and no exclusion applies, so you are eligible.",
          "ಜಮೀನು ಈಗ ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ದಾಖಲಾಗಿದೆ ಮತ್ತು ಯಾವುದೇ ಹೊರಗಿಡುವ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ, ಆದ್ದರಿಂದ ನೀವು ಅರ್ಹರು.",
          [ACRES]),
        T("pk-n1", N, "I own {a} acres. I also run a small rice mill, and I paid income tax last year.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಒಂದು ಸಣ್ಣ ಅಕ್ಕಿ ಗಿರಣಿಯೂ ನಡೆಸುತ್ತೇನೆ, ಕಳೆದ ವರ್ಷ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿದ್ದೇನೆ.",
          "A family in which any member paid income tax in the last assessment year is excluded from PM-KISAN.",
          "ಕಳೆದ ಮೌಲ್ಯಮಾಪನ ವರ್ಷದಲ್ಲಿ ಕುಟುಂಬದ ಯಾರಾದರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿದ್ದರೆ ಆ ಕುಟುಂಬಕ್ಕೆ ಪಿಎಂ-ಕಿಸಾನ್ ಸಿಗುವುದಿಲ್ಲ.",
          [ACRES]),
        T("pk-n2", N, "I have {a} acres in my name. My spouse is a permanent teacher in a government high school.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಮನೆಯವರು ಸರ್ಕಾರಿ ಪ್ರೌಢಶಾಲೆಯಲ್ಲಿ ಕಾಯಂ ಶಿಕ್ಷಕರಾಗಿದ್ದಾರೆ.",
          "A family with a serving State/Central government employee (other than MTS / Class IV / Group D) is excluded.",
          "ಕುಟುಂಬದಲ್ಲಿ ಸೇವೆಯಲ್ಲಿರುವ ರಾಜ್ಯ/ಕೇಂದ್ರ ಸರ್ಕಾರಿ ನೌಕರರು (ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ) ಇದ್ದರೆ ಆ ಕುಟುಂಬ ಅರ್ಹವಲ್ಲ.",
          [ACRES]),
        T("pk-n3", N, "I retired as a Revenue Inspector (Group C) and get a pension of Rs {p} per month. I own {a} acres.",
          "ನಾನು ಕಂದಾಯ ನಿರೀಕ್ಷಕ (ಗ್ರೂಪ್ ಸಿ) ಹುದ್ದೆಯಿಂದ ನಿವೃತ್ತಿ ಹೊಂದಿದ್ದೇನೆ, ತಿಂಗಳಿಗೆ ರೂ.{p} ಪಿಂಚಣಿ ಬರುತ್ತದೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ.",
          "Retired government employees with a monthly pension of Rs 10,000 or more (other than MTS / Class IV / Group D) are excluded.",
          "ತಿಂಗಳಿಗೆ ರೂ.10,000 ಅಥವಾ ಹೆಚ್ಚು ಪಿಂಚಣಿ ಪಡೆಯುವ ನಿವೃತ್ತ ಸರ್ಕಾರಿ ನೌಕರರು (ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿ / ವರ್ಗ-4 / ಗ್ರೂಪ್ ಡಿ ಹೊರತುಪಡಿಸಿ) ಅರ್ಹರಲ್ಲ.",
          [ACRES, ch("p", [18000, 24000, 32000]), ch("age", [62, 66, 70])]),
        T("pk-n4", N, "I am a practising {prof} registered with the {body}, and I also own {a} acres that I cultivate.",
          "ನಾನು {body_kn} ನಲ್ಲಿ ನೋಂದಾಯಿತ, ಪ್ರಾಕ್ಟೀಸ್ ಮಾಡುತ್ತಿರುವ {prof_kn}. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಜಮೀನೂ ಇದೆ, ಕೃಷಿ ಮಾಡುತ್ತೇನೆ.",
          "Doctors, engineers, lawyers, chartered accountants and architects registered with professional bodies and practising are excluded.",
          "ವೃತ್ತಿಪರ ಸಂಸ್ಥೆಗಳಲ್ಲಿ ನೋಂದಾಯಿತರಾಗಿ ವೃತ್ತಿ ನಡೆಸುತ್ತಿರುವ ವೈದ್ಯರು, ಇಂಜಿನಿಯರ್‌ಗಳು, ವಕೀಲರು, ಲೆಕ್ಕಪರಿಶೋಧಕರು (CA) ಮತ್ತು ವಾಸ್ತುಶಿಲ್ಪಿಗಳು ಅರ್ಹರಲ್ಲ.",
          [ACRES, [{"prof": "doctor", "body": "Karnataka Medical Council", "prof_kn": "ವೈದ್ಯ", "body_kn": "ಕರ್ನಾಟಕ ವೈದ್ಯಕೀಯ ಪರಿಷತ್ತು"},
                   {"prof": "lawyer", "body": "Karnataka State Bar Council", "prof_kn": "ವಕೀಲ", "body_kn": "ಕರ್ನಾಟಕ ರಾಜ್ಯ ವಕೀಲರ ಪರಿಷತ್ತು"},
                   {"prof": "chartered accountant", "body": "ICAI", "prof_kn": "ಲೆಕ್ಕಪರಿಶೋಧಕ (CA)", "body_kn": "ICAI"}]]),
        T("pk-n5", N, "I have {a} acres in my name. My spouse {pol}.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಮನೆಯವರು {pol_kn}.",
          "Families with a present or former MLA / MP / minister / mayor / District Panchayat chairperson are excluded.",
          "ಹಾಲಿ ಅಥವಾ ಮಾಜಿ ಶಾಸಕರು / ಸಂಸದರು / ಸಚಿವರು / ಮೇಯರ್ / ಜಿಲ್ಲಾ ಪಂಚಾಯಿತಿ ಅಧ್ಯಕ್ಷರು ಇರುವ ಕುಟುಂಬಗಳು ಅರ್ಹವಲ್ಲ.",
          [ACRES, [{"pol": "is the present Zilla Panchayat president of our district", "pol_kn": "ಈಗ ನಮ್ಮ ಜಿಲ್ಲಾ ಪಂಚಾಯಿತಿ ಅಧ್ಯಕ್ಷರಾಗಿದ್ದಾರೆ"},
                   {"pol": "was our MLA from 2013 to 2018", "pol_kn": "2013 ರಿಂದ 2018 ರವರೆಗೆ ನಮ್ಮ ಶಾಸಕರಾಗಿದ್ದರು"}]]),
        T("pk-n6", N, "I cultivate {a} acres, but the RTC is still in my father's name. I have no land in my own name.",
          "ನಾನು {a} ಎಕರೆ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ, ಆದರೆ ಪಹಣಿ ಇನ್ನೂ ನನ್ನ ತಂದೆಯ ಹೆಸರಿನಲ್ಲಿದೆ. ನನ್ನ ಹೆಸರಿನಲ್ಲಿ ಯಾವ ಜಮೀನೂ ಇಲ್ಲ.",
          "PM-KISAN needs cultivable land in your own name; the land is in your father's name, so you cannot apply separately (your father may apply).",
          "ಪಿಎಂ-ಕಿಸಾನ್‌ಗೆ ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಸಾಗುವಳಿ ಜಮೀನು ಇರಬೇಕು; ಜಮೀನು ತಂದೆಯ ಹೆಸರಿನಲ್ಲಿರುವುದರಿಂದ ನೀವು ಪ್ರತ್ಯೇಕವಾಗಿ ಅರ್ಜಿ ಹಾಕಲು ಸಾಧ್ಯವಿಲ್ಲ (ತಂದೆ ಅರ್ಜಿ ಹಾಕಬಹುದು).",
          [ACRES, ch("age", [24, 27, 30, 33])]),
        T("pk-n7", N, "I am a tenant farmer. I cultivate {a} acres on lease and do not own any land.",
          "ನಾನು ಗೇಣಿದಾರ ರೈತ. {a} ಎಕರೆ ಗುತ್ತಿಗೆ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ, ನನ್ನ ಹೆಸರಿನಲ್ಲಿ ಸ್ವಂತ ಜಮೀನು ಇಲ್ಲ.",
          "Only landholding farmer families with cultivable land in their names are eligible; tenant farmers without their own land are not covered.",
          "ತಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಸಾಗುವಳಿ ಜಮೀನು ಇರುವ ರೈತ ಕುಟುಂಬಗಳು ಮಾತ್ರ ಅರ್ಹ; ಸ್ವಂತ ಜಮೀನು ಇಲ್ಲದ ಗೇಣಿದಾರರು ಒಳಪಡುವುದಿಲ್ಲ.",
          [ACRES]),
        T("pk-n8", N, "Our temple trust owns {a} acres of farmland and I manage it as the trust secretary.",
          "ನಮ್ಮ ದೇವಸ್ಥಾನದ ಟ್ರಸ್ಟ್ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಕೃಷಿ ಜಮೀನು ಇದೆ, ನಾನು ಟ್ರಸ್ಟ್ ಕಾರ್ಯದರ್ಶಿಯಾಗಿ ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ.",
          "All institutional landholders (such as trusts) are excluded from PM-KISAN.",
          "ಟ್ರಸ್ಟ್‌ನಂತಹ ಎಲ್ಲಾ ಸಾಂಸ್ಥಿಕ ಭೂಹಿಡುವಳಿದಾರರು ಪಿಎಂ-ಕಿಸಾನ್‌ಗೆ ಅರ್ಹರಲ್ಲ.",
          [ch("a", [6, 10, 20])],
          ask_en="Can the trust get PM-KISAN?", ask_kn="ಟ್ರಸ್ಟ್‌ಗೆ ಪಿಎಂ-ಕಿಸಾನ್ ಸಿಗುತ್ತದೆಯೇ?"),
        T("pk-v1", V, "I own {a} acres. I retired from a government job and get a monthly pension.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಸರ್ಕಾರಿ ನೌಕರಿಯಿಂದ ನಿವೃತ್ತಿ ಹೊಂದಿದ್ದೇನೆ, ತಿಂಗಳ ಪಿಂಚಣಿ ಬರುತ್ತದೆ.",
          "Retired government employees are excluded if the pension is Rs 10,000 or more per month, unless they were MTS / Class IV / Group D; your pension amount and post are needed.",
          "ನಿವೃತ್ತ ಸರ್ಕಾರಿ ನೌಕರರ ಪಿಂಚಣಿ ತಿಂಗಳಿಗೆ ರೂ.10,000 ಅಥವಾ ಹೆಚ್ಚು ಇದ್ದರೆ ಅರ್ಹರಲ್ಲ (ಗ್ರೂಪ್ ಡಿ / ವರ್ಗ-4 ಹೊರತುಪಡಿಸಿ); ನಿಮ್ಮ ಪಿಂಚಣಿ ಮೊತ್ತ ಮತ್ತು ಹುದ್ದೆ ತಿಳಿಯಬೇಕು.",
          [ACRES, ch("age", [62, 65, 69])]),
        T("pk-v2", V, "I own {a} acres and run a small grocery shop. My son files our tax returns online; I am not sure whether any tax was actually paid last year.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ಒಂದು ಸಣ್ಣ ದಿನಸಿ ಅಂಗಡಿಯೂ ಇದೆ. ಮಗ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ತೆರಿಗೆ ರಿಟರ್ನ್ ಹಾಕುತ್ತಾನೆ; ಕಳೆದ ವರ್ಷ ನಿಜವಾಗಿ ತೆರಿಗೆ ಕಟ್ಟಿದೆಯೋ ಇಲ್ಲವೋ ಗೊತ್ತಿಲ್ಲ.",
          "If anyone in the family paid income tax in the last assessment year, the family is excluded; you must check whether tax was actually paid.",
          "ಕಳೆದ ಮೌಲ್ಯಮಾಪನ ವರ್ಷದಲ್ಲಿ ಕುಟುಂಬದ ಯಾರಾದರೂ ಆದಾಯ ತೆರಿಗೆ ಕಟ್ಟಿದ್ದರೆ ಅರ್ಹರಲ್ಲ; ನಿಜವಾಗಿ ತೆರಿಗೆ ಕಟ್ಟಲಾಗಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES, ch("age", [48, 52, 56])]),
        T("pk-v3", V, "My father died last year. His {a} acres are being transferred to my name, but the khata change (mutation) is still pending at the taluk office.",
          "ಕಳೆದ ವರ್ಷ ತಂದೆ ತೀರಿಕೊಂಡರು. ಅವರ {a} ಎಕರೆ ಜಮೀನು ನನ್ನ ಹೆಸರಿಗೆ ವರ್ಗಾವಣೆ ಆಗುತ್ತಿದೆ, ಆದರೆ ಖಾತೆ ಬದಲಾವಣೆ ಇನ್ನೂ ತಾಲ್ಲೂಕು ಕಚೇರಿಯಲ್ಲಿ ಬಾಕಿ ಇದೆ.",
          "Eligibility needs land recorded in your name; until the mutation is completed this must be verified.",
          "ಅರ್ಹತೆಗೆ ಜಮೀನು ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ದಾಖಲಾಗಿರಬೇಕು; ಖಾತೆ ಬದಲಾವಣೆ ಮುಗಿಯುವವರೆಗೆ ಇದನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES]),
        T("pk-v4", V, "I have {a} acres in my name. My spouse works in the forest department, but I am not sure if the post is permanent or daily-wage.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಮನೆಯವರು ಅರಣ್ಯ ಇಲಾಖೆಯಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾರೆ, ಆದರೆ ಅದು ಕಾಯಂ ಹುದ್ದೆಯೋ ದಿನಗೂಲಿಯೋ ಗೊತ್ತಿಲ್ಲ.",
          "Regular government employees make the family ineligible, but Group D / MTS staff do not; the exact post must be checked.",
          "ಕಾಯಂ ಸರ್ಕಾರಿ ನೌಕರರಿದ್ದರೆ ಕುಟುಂಬ ಅರ್ಹವಲ್ಲ, ಆದರೆ ಗ್ರೂಪ್ ಡಿ / ಬಹುಕಾರ್ಯ ಸಿಬ್ಬಂದಿಗೆ ಈ ನಿಯಮ ಅನ್ವಯಿಸುವುದಿಲ್ಲ; ನಿಖರವಾದ ಹುದ್ದೆಯನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES]),
    ])

# ---------------------------------------------------------------- 02 PMFBY
SCHEMES["pmfby"] = dict(
    name="PMFBY (crop insurance)", name_kn="ಫಸಲ್ ಬಿಮಾ (ಬೆಳೆ ವಿಮೆ)", src="02_pmfby.md",
    docs_en="Photo, Aadhaar/ID proof, bank passbook, RTC/Pahani or tenancy agreement, declaration of crop sown",
    docs_kn="ಭಾವಚಿತ್ರ, ಆಧಾರ್/ಗುರುತಿನ ಚೀಟಿ, ಬ್ಯಾಂಕ್ ಪಾಸ್‌ಬುಕ್, ಪಹಣಿ/RTC ಅಥವಾ ಗೇಣಿ ಒಪ್ಪಂದ, ಬಿತ್ತಿದ ಬೆಳೆಯ ಘೋಷಣೆ",
    apply_en="Your bank, nearest CSC, or pmfby.gov.in (Farmer Corner), before the season's cut-off date",
    apply_kn="ನಿಮ್ಮ ಬ್ಯಾಂಕ್, ಹತ್ತಿರದ CSC ಅಥವಾ pmfby.gov.in (Farmer Corner), ಹಂಗಾಮಿನ ಕೊನೆಯ ದಿನಾಂಕದ ಒಳಗೆ",
    note_en="Notified crops, premium rates and cut-off dates change every season; " + GEN_NOTE_EN,
    note_kn="ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳು, ಪ್ರೀಮಿಯಂ ದರ ಮತ್ತು ಕೊನೆಯ ದಿನಾಂಕ ಪ್ರತಿ ಹಂಗಾಮಿಗೆ ಬದಲಾಗುತ್ತವೆ; " + GEN_NOTE_KN,
    counts={E: 10, N: 10, V: 5},
    templates=[
        T("fb-e1", E, "I own {a} acres and will sow {crop} this {season} season. The RSK officer told me {crop} is notified for our hobli and enrolment is still open.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ಈ {season_kn} ಹಂಗಾಮಿನಲ್ಲಿ {crop_kn} ಬಿತ್ತುತ್ತೇನೆ. ನಮ್ಮ ಹೋಬಳಿಗೆ {crop_kn} ಅಧಿಸೂಚಿತ ಬೆಳೆ, ನೋಂದಣಿ ಇನ್ನೂ ನಡೆಯುತ್ತಿದೆ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ಅಧಿಕಾರಿ ಹೇಳಿದ್ದಾರೆ.",
          "You grow a notified crop in a notified area, have land records, and are enrolling within the window.",
          "ನೀವು ಅಧಿಸೂಚಿತ ಪ್ರದೇಶದಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆ ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ, ಜಮೀನು ದಾಖಲೆ ಇದೆ ಮತ್ತು ನೋಂದಣಿ ಅವಧಿಯೊಳಗೆ ಅರ್ಜಿ ಹಾಕುತ್ತಿದ್ದೀರಿ.",
          [ACRES, CROPS_K]),
        T("fb-e2", E, "I am a tenant farmer with a written lease agreement for {a} acres. I grow {crop}, which is notified in our area, and the last date is next week.",
          "ನಾನು {a} ಎಕರೆಗೆ ಲಿಖಿತ ಗೇಣಿ ಒಪ್ಪಂದ ಇರುವ ಗೇಣಿದಾರ ರೈತ. ನಮ್ಮ ಪ್ರದೇಶದಲ್ಲಿ ಅಧಿಸೂಚಿತವಾಗಿರುವ {crop_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಕೊನೆಯ ದಿನಾಂಕ ಮುಂದಿನ ವಾರ.",
          "Tenant farmers with a valid land tenure agreement are covered for notified crops in notified areas.",
          "ಮಾನ್ಯವಾದ ಗೇಣಿ ಒಪ್ಪಂದ ಇರುವ ಗೇಣಿದಾರರಿಗೂ ಅಧಿಸೂಚಿತ ಪ್ರದೇಶದ ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳಿಗೆ ವಿಮೆ ಸಿಗುತ್ತದೆ.",
          [ACRES, CROPS_K]),
        T("fb-e3", E, "I am a sharecropper on {a} acres with a written agreement with the landowner. My {crop} crop is notified here and enrolment is open.",
          "ನಾನು ಭೂಮಾಲೀಕರೊಂದಿಗೆ ಲಿಖಿತ ಒಪ್ಪಂದ ಮಾಡಿಕೊಂಡು {a} ಎಕರೆಯಲ್ಲಿ ಪಾಲು ಬೆಳೆ ಮಾಡುತ್ತೇನೆ. ನನ್ನ {crop_kn} ಬೆಳೆ ಇಲ್ಲಿ ಅಧಿಸೂಚಿತ, ನೋಂದಣಿ ನಡೆಯುತ್ತಿದೆ.",
          "Sharecroppers with a valid agreement growing notified crops in notified areas are eligible.",
          "ಮಾನ್ಯ ಒಪ್ಪಂದ ಇರುವ ಪಾಲು ಬೆಳೆಗಾರರು ಅಧಿಸೂಚಿತ ಪ್ರದೇಶದಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆ ಬೆಳೆದರೆ ಅರ್ಹರು.",
          [ACRES, CROPS_K]),
        T("fb-e4", E, "I have a KCC crop loan from the bank for {crop} on my {a} acres. The crop is notified and the enrolment window is open.",
          "ನನ್ನ {a} ಎಕರೆಯ {crop_kn} ಬೆಳೆಗೆ ಬ್ಯಾಂಕ್‌ನಿಂದ KCC ಬೆಳೆ ಸಾಲ ಪಡೆದಿದ್ದೇನೆ. ಬೆಳೆ ಅಧಿಸೂಚಿತ, ನೋಂದಣಿ ಅವಧಿ ತೆರೆದಿದೆ.",
          "You grow a notified crop on your own land within the window; you can enrol through your bank, a CSC or pmfby.gov.in before the cut-off.",
          "ನಿಮ್ಮ ಜಮೀನಿನಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆ ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ ಮತ್ತು ನೋಂದಣಿ ಅವಧಿ ಇದೆ; ಕೊನೆಯ ದಿನಾಂಕದ ಮೊದಲು ಬ್ಯಾಂಕ್, CSC ಅಥವಾ pmfby.gov.in ಮೂಲಕ ನೋಂದಾಯಿಸಬಹುದು.",
          [ACRES, CROPS_K]),
        T("fb-n1", N, "I sowed {crop} on my {a} acres two months ago. I did not enrol, and the RSK says the last date for this season has already passed.",
          "ಎರಡು ತಿಂಗಳ ಹಿಂದೆ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಬಿತ್ತಿದ್ದೇನೆ. ನೋಂದಣಿ ಮಾಡಿಲ್ಲ, ಈ ಹಂಗಾಮಿನ ಕೊನೆಯ ದಿನಾಂಕ ಮುಗಿದಿದೆ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಹೇಳುತ್ತಿದೆ.",
          "Enrolment must be done before the season's notified cut-off date; the window for this season has closed.",
          "ಹಂಗಾಮಿನ ಅಧಿಸೂಚಿತ ಕೊನೆಯ ದಿನಾಂಕದ ಒಳಗೆ ನೋಂದಣಿ ಆಗಬೇಕು; ಈ ಹಂಗಾಮಿನ ಅವಧಿ ಮುಗಿದಿದೆ.",
          [ACRES, CROPS_K]),
        T("fb-n2", N, "I grow {ncrop} on {a} acres. The agriculture officer told me {ncrop} is not a notified crop in our hobli this season.",
          "ನಾನು {a} ಎಕರೆಯಲ್ಲಿ {ncrop_kn} ಬೆಳೆಯುತ್ತೇನೆ. ಈ ಹಂಗಾಮಿನಲ್ಲಿ ನಮ್ಮ ಹೋಬಳಿಗೆ {ncrop_kn} ಅಧಿಸೂಚಿತ ಬೆಳೆ ಅಲ್ಲ ಎಂದು ಕೃಷಿ ಅಧಿಕಾರಿ ಹೇಳಿದರು.",
          "PMFBY covers only notified crops in notified areas; your crop is not notified for your area this season.",
          "ಫಸಲ್ ಬಿಮಾ ಅಧಿಸೂಚಿತ ಪ್ರದೇಶದ ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳಿಗೆ ಮಾತ್ರ; ನಿಮ್ಮ ಬೆಳೆ ಈ ಹಂಗಾಮಿನಲ್ಲಿ ನಿಮ್ಮ ಪ್ರದೇಶಕ್ಕೆ ಅಧಿಸೂಚಿತವಾಗಿಲ್ಲ.",
          [ACRES, [{"ncrop": "marigold", "ncrop_kn": "ಚೆಂಡು ಹೂ"}, {"ncrop": "coriander", "ncrop_kn": "ಕೊತ್ತಂಬರಿ"},
                   {"ncrop": "cucumber", "ncrop_kn": "ಸೌತೆಕಾಯಿ"}]]),
        T("fb-n3", N, "My {crop} crop on {a} acres was damaged by flood, and I already received full compensation for this same loss from another insurance policy.",
          "ನನ್ನ {a} ಎಕರೆಯ {crop_kn} ಬೆಳೆ ನೆರೆಯಿಂದ ಹಾಳಾಯಿತು, ಇದೇ ನಷ್ಟಕ್ಕೆ ಬೇರೆ ವಿಮಾ ಪಾಲಿಸಿಯಿಂದ ಪೂರ್ಣ ಪರಿಹಾರ ಈಗಾಗಲೇ ಪಡೆದಿದ್ದೇನೆ.",
          "A farmer must not have received compensation for the same crop loss from any other source.",
          "ಅದೇ ಬೆಳೆ ನಷ್ಟಕ್ಕೆ ಬೇರೆ ಯಾವುದೇ ಮೂಲದಿಂದ ಪರಿಹಾರ ಪಡೆದಿದ್ದರೆ ಫಸಲ್ ಬಿಮಾ ಪರಿಹಾರ ಸಿಗುವುದಿಲ್ಲ.",
          [ACRES, CROPS_K],
          ask_en="Can I also claim under PMFBY for the same loss?", ask_kn="ಅದೇ ನಷ್ಟಕ್ಕೆ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆಯಲ್ಲೂ ಪರಿಹಾರ ಪಡೆಯಬಹುದಾ?"),
        T("fb-n4", N, "I cultivate {a} acres on a verbal arrangement with the owner. There is no written lease, and the land is not in my name.",
          "ಮಾಲೀಕರೊಂದಿಗೆ ಬಾಯಿಮಾತಿನ ಒಪ್ಪಂದದ ಮೇಲೆ {a} ಎಕರೆ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ. ಲಿಖಿತ ಗೇಣಿ ಒಪ್ಪಂದ ಇಲ್ಲ, ಜಮೀನು ನನ್ನ ಹೆಸರಿನಲ್ಲೂ ಇಲ್ಲ.",
          "PMFBY requires a valid land record or a valid land tenure agreement; with neither, you cannot enrol.",
          "ಫಸಲ್ ಬಿಮಾಗೆ ಮಾನ್ಯ ಜಮೀನು ದಾಖಲೆ ಅಥವಾ ಮಾನ್ಯ ಗೇಣಿ ಒಪ್ಪಂದ ಬೇಕು; ಎರಡೂ ಇಲ್ಲದಿದ್ದರೆ ನೋಂದಣಿ ಸಾಧ್ಯವಿಲ್ಲ.",
          [ACRES]),
        T("fb-n5", N, "I filled the PMFBY form on the portal for my {a} acres of {crop}, chose 'Pay Later' and never paid the premium. The last date has now passed.",
          "ನನ್ನ {a} ಎಕರೆ {crop_kn} ಬೆಳೆಗೆ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಫಸಲ್ ಬಿಮಾ ಅರ್ಜಿ ತುಂಬಿ 'Pay Later' ಆಯ್ಕೆ ಮಾಡಿದೆ, ಪ್ರೀಮಿಯಂ ಕಟ್ಟಲೇ ಇಲ್ಲ. ಈಗ ಕೊನೆಯ ದಿನಾಂಕ ಮುಗಿದಿದೆ.",
          "Farmers who do not pay their premium share are not covered; non-payment can cancel the insurance.",
          "ಪ್ರೀಮಿಯಂ ಪಾಲನ್ನು ಕಟ್ಟದ ರೈತರಿಗೆ ವಿಮಾ ರಕ್ಷಣೆ ಇರುವುದಿಲ್ಲ; ಪ್ರೀಮಿಯಂ ಕಟ್ಟದಿದ್ದರೆ ವಿಮೆ ರದ್ದಾಗಬಹುದು.",
          [ACRES, CROPS_K]),
        T("fb-v1", V, "I will sow {crop} on my {a} acres next week. I don't know if {crop} is notified for my hobli this season.",
          "ಮುಂದಿನ ವಾರ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಬಿತ್ತುತ್ತೇನೆ. ಈ ಹಂಗಾಮಿನಲ್ಲಿ ನಮ್ಮ ಹೋಬಳಿಗೆ {crop_kn} ಅಧಿಸೂಚಿತವೋ ಇಲ್ಲವೋ ಗೊತ್ತಿಲ್ಲ.",
          "Coverage depends on the crop being notified for your area this season; check with the RSK or your bank.",
          "ಈ ಹಂಗಾಮಿನಲ್ಲಿ ನಿಮ್ಮ ಪ್ರದೇಶಕ್ಕೆ ಬೆಳೆ ಅಧಿಸೂಚಿತವಾಗಿದ್ದರೆ ಮಾತ್ರ ವಿಮೆ; ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
          [ACRES, CROPS_K]),
        T("fb-v2", V, "I am a tenant on {a} acres. The owner says he will give a written agreement, but nothing is signed yet.",
          "ನಾನು {a} ಎಕರೆಯ ಗೇಣಿದಾರ. ಮಾಲೀಕರು ಲಿಖಿತ ಒಪ್ಪಂದ ಕೊಡುತ್ತೇನೆ ಎನ್ನುತ್ತಾರೆ, ಆದರೆ ಇನ್ನೂ ಯಾವುದಕ್ಕೂ ಸಹಿ ಆಗಿಲ್ಲ.",
          "Tenants need a valid tenancy agreement; until it is signed, eligibility cannot be confirmed.",
          "ಗೇಣಿದಾರರಿಗೆ ಮಾನ್ಯ ಗೇಣಿ ಒಪ್ಪಂದ ಬೇಕು; ಸಹಿ ಆಗುವವರೆಗೆ ಅರ್ಹತೆ ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.",
          [ACRES]),
    ])

# ---------------------------------------------------------------- 03 KCC
SCHEMES["kcc"] = dict(
    name="Kisan Credit Card (KCC)", name_kn="ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (KCC)", src="03_kcc.md",
    docs_en="Application form, 2 passport photos, ID and address proof (Aadhaar / Voter ID), RTC/Pahani certified by revenue authorities, crops grown with acreage",
    docs_kn="ಅರ್ಜಿ ನಮೂನೆ, 2 ಪಾಸ್‌ಪೋರ್ಟ್ ಫೋಟೋ, ಗುರುತು ಮತ್ತು ವಿಳಾಸ ದಾಖಲೆ (ಆಧಾರ್ / ಮತದಾರರ ಚೀಟಿ), ಕಂದಾಯ ಅಧಿಕಾರಿಗಳಿಂದ ದೃಢೀಕರಿಸಿದ ಪಹಣಿ/RTC, ಬೆಳೆ ಮತ್ತು ವಿಸ್ತೀರ್ಣದ ವಿವರ",
    apply_en="Any bank branch (commercial bank, Regional Rural Bank, cooperative bank / PACS) or the bank's website",
    apply_kn="ಯಾವುದೇ ಬ್ಯಾಂಕ್ ಶಾಖೆ (ವಾಣಿಜ್ಯ ಬ್ಯಾಂಕ್, ಗ್ರಾಮೀಣ ಬ್ಯಾಂಕ್, ಸಹಕಾರಿ ಬ್ಯಾಂಕ್ / PACS) ಅಥವಾ ಬ್ಯಾಂಕ್ ವೆಬ್‌ಸೈಟ್",
    note_en="Loan limits and interest rates are set by the bank and RBI and change over time; confirm current limits with your bank.",
    note_kn="ಸಾಲದ ಮಿತಿ ಮತ್ತು ಬಡ್ಡಿ ದರವನ್ನು ಬ್ಯಾಂಕ್ ಮತ್ತು RBI ನಿರ್ಧರಿಸುತ್ತವೆ, ಕಾಲಕಾಲಕ್ಕೆ ಬದಲಾಗುತ್ತವೆ; ಪ್ರಸ್ತುತ ಮಿತಿಯನ್ನು ನಿಮ್ಮ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
    counts={E: 11, N: 8, V: 6},
    templates=[
        T("kc-e1", E, "I own {a} acres and grow {crop}. I want a crop loan for seeds and fertiliser.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, {crop_kn} ಬೆಳೆಯುತ್ತೇನೆ. ಬೀಜ ಮತ್ತು ಗೊಬ್ಬರಕ್ಕೆ ಬೆಳೆ ಸಾಲ ಬೇಕು.",
          "Owner cultivators aged 18 to 75 are eligible for a Kisan Credit Card.",
          "18 ರಿಂದ 75 ವರ್ಷದೊಳಗಿನ ಸ್ವಂತ ಜಮೀನಿನ ರೈತರು ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್‌ಗೆ ಅರ್ಹರು.",
          [ACRES, CROPS_K, ch("age", [24, 31, 38, 45, 52, 59])]),
        T("kc-e2", E, "I cultivate {a} acres as an oral lessee; there is no written lease.",
          "ನಾನು ಬಾಯಿಮಾತಿನ ಗೇಣಿಯ ಮೇಲೆ {a} ಎಕರೆ ಕೃಷಿ ಮಾಡುತ್ತೇನೆ; ಲಿಖಿತ ಒಪ್ಪಂದ ಇಲ್ಲ.",
          "Tenant farmers, oral lessees and sharecroppers are eligible for KCC.",
          "ಗೇಣಿದಾರರು, ಬಾಯಿಮಾತಿನ ಗೇಣಿದಾರರು ಮತ್ತು ಪಾಲು ಬೆಳೆಗಾರರು KCC ಗೆ ಅರ್ಹರು.",
          [ACRES, ch("age", [28, 35, 42, 50])]),
        T("kc-e3", E, "Four other landless farmers and I have formed a Joint Liability Group. We farm leased land together.",
          "ಇನ್ನೂ ನಾಲ್ಕು ಭೂರಹಿತ ರೈತರು ಮತ್ತು ನಾನು ಸೇರಿ ಜಂಟಿ ಹೊಣೆಗಾರಿಕೆ ಗುಂಪು (JLG) ಮಾಡಿಕೊಂಡಿದ್ದೇವೆ. ಗುತ್ತಿಗೆ ಜಮೀನಿನಲ್ಲಿ ಒಟ್ಟಿಗೆ ಕೃಷಿ ಮಾಡುತ್ತೇವೆ.",
          "Self Help Groups and Joint Liability Groups of farmers, including tenant farmers, are eligible for KCC.",
          "ಗೇಣಿದಾರರನ್ನೂ ಒಳಗೊಂಡ ರೈತರ ಸ್ವಸಹಾಯ ಗುಂಪುಗಳು ಮತ್ತು ಜಂಟಿ ಹೊಣೆಗಾರಿಕೆ ಗುಂಪುಗಳು KCC ಗೆ ಅರ್ಹ.",
          [ch("age", [26, 33, 40])],
          ask_en="Can our group get a Kisan Credit Card?", ask_kn="ನಮ್ಮ ಗುಂಪಿಗೆ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಸಿಗುತ್ತದೆಯೇ?"),
        T("kc-e4", E, "I own {a} acres. My son, who is my legal heir, has agreed to be my co-borrower.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ನನ್ನ ಕಾನೂನುಬದ್ಧ ವಾರಸುದಾರನಾದ ಮಗ ಸಹ-ಸಾಲಗಾರನಾಗಲು ಒಪ್ಪಿದ್ದಾನೆ.",
          "Your age is within 18 to 75, and as a senior citizen you have the required legal-heir co-borrower.",
          "ನಿಮ್ಮ ವಯಸ್ಸು 18 ರಿಂದ 75 ರ ಒಳಗಿದೆ, ಹಿರಿಯ ನಾಗರಿಕರಿಗೆ ಬೇಕಾದ ವಾರಸುದಾರ ಸಹ-ಸಾಲಗಾರರೂ ಇದ್ದಾರೆ.",
          [ACRES, ch("age", [66, 69, 72, 74])]),
        T("kc-e5", E, "I own {a} acres and also have 4 dairy cows. I want KCC for working capital for my dairy.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, 4 ಹಾಲು ಕೊಡುವ ಹಸುಗಳೂ ಇವೆ. ಹೈನುಗಾರಿಕೆಯ ದುಡಿಯುವ ಬಂಡವಾಳಕ್ಕೆ KCC ಬೇಕು.",
          "KCC covers working capital for animal husbandry as well as crops, and owner cultivators are eligible.",
          "KCC ಬೆಳೆಗಳ ಜೊತೆಗೆ ಪಶುಸಂಗೋಪನೆಯ ದುಡಿಯುವ ಬಂಡವಾಳಕ್ಕೂ ಅನ್ವಯಿಸುತ್ತದೆ, ಸ್ವಂತ ಜಮೀನಿನ ರೈತರು ಅರ್ಹರು.",
          [ACRES, ch("age", [30, 41, 47])]),
        T("kc-n1", N, "My grandfather gifted me {a} acres. I want to take a Kisan Credit Card.",
          "ನನ್ನ ಅಜ್ಜ {a} ಎಕರೆ ಜಮೀನು ನನಗೆ ದಾನ ಮಾಡಿದ್ದಾರೆ. ನನಗೆ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಬೇಕು.",
          "The minimum age for KCC is 18 years.",
          "KCC ಗೆ ಕನಿಷ್ಠ ವಯಸ್ಸು 18 ವರ್ಷ.",
          [ACRES, ch("age", [16, 17])]),
        T("kc-n2", N, "I own {a} acres and want a new Kisan Credit Card.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ಹೊಸ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಬೇಕು.",
          "The maximum age to apply for KCC is 75 years.",
          "KCC ಗೆ ಅರ್ಜಿ ಹಾಕಲು ಗರಿಷ್ಠ ವಯಸ್ಸು 75 ವರ್ಷ.",
          [ACRES, ch("age", [76, 78, 81])]),
        T("kc-n3", N, "I run a mobile phone shop in town. I don't own or cultivate any land, and I don't do dairy or fishing.",
          "ನಾನು ಪಟ್ಟಣದಲ್ಲಿ ಮೊಬೈಲ್ ಅಂಗಡಿ ನಡೆಸುತ್ತೇನೆ. ಯಾವ ಜಮೀನೂ ಇಲ್ಲ, ಕೃಷಿ ಮಾಡುವುದಿಲ್ಲ, ಹೈನುಗಾರಿಕೆ ಅಥವಾ ಮೀನುಗಾರಿಕೆಯೂ ಇಲ್ಲ.",
          "KCC is only for farmers' agricultural and allied activities; a non-farm shop does not qualify.",
          "KCC ರೈತರ ಕೃಷಿ ಮತ್ತು ಸಂಬಂಧಿತ ಚಟುವಟಿಕೆಗಳಿಗೆ ಮಾತ್ರ; ಕೃಷಿಯೇತರ ಅಂಗಡಿಗೆ ಸಿಗುವುದಿಲ್ಲ.",
          [ch("age", [27, 34])],
          ask_en="Can I get a Kisan Credit Card loan for my shop?", ask_kn="ನನ್ನ ಅಂಗಡಿಗೆ ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಸಾಲ ಸಿಗುತ್ತದೆಯೇ?"),
        T("kc-v1", V, "I own {a} acres. My children live in Bengaluru and I am not sure if anyone will sign as co-borrower.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಮಕ್ಕಳು ಬೆಂಗಳೂರಿನಲ್ಲಿದ್ದಾರೆ, ಯಾರಾದರೂ ಸಹ-ಸಾಲಗಾರರಾಗಿ ಸಹಿ ಹಾಕುತ್ತಾರೋ ಗೊತ್ತಿಲ್ಲ.",
          "Senior citizen applicants must have a legal-heir co-borrower; this must be confirmed before the bank can sanction.",
          "ಹಿರಿಯ ನಾಗರಿಕ ಅರ್ಜಿದಾರರಿಗೆ ವಾರಸುದಾರ ಸಹ-ಸಾಲಗಾರರು ಕಡ್ಡಾಯ; ಇದು ಖಚಿತವಾದ ನಂತರವೇ ಬ್ಯಾಂಕ್ ಮಂಜೂರು ಮಾಡಬಹುದು.",
          [ACRES, ch("age", [67, 70, 73])]),
        T("kc-v2", V, "I own {a} acres. I have an old crop loan at the cooperative bank that has been overdue for two years.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಸಹಕಾರಿ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಹಳೆಯ ಬೆಳೆ ಸಾಲ ಎರಡು ವರ್ಷದಿಂದ ಬಾಕಿ ಇದೆ.",
          "You meet the basic eligibility, but the bank decides based on repayment capacity and existing loans; check with the bank.",
          "ಮೂಲ ಅರ್ಹತೆ ಇದೆ, ಆದರೆ ಮರುಪಾವತಿ ಸಾಮರ್ಥ್ಯ ಮತ್ತು ಹಳೆಯ ಸಾಲ ನೋಡಿ ಬ್ಯಾಂಕ್ ತೀರ್ಮಾನಿಸುತ್ತದೆ; ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ವಿಚಾರಿಸಿ.",
          [ACRES, ch("age", [39, 46, 53])]),
        T("kc-v3", V, "I own {a} acres and want a KCC limit of Rs {lim} lakh, but I don't want to mortgage my land.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ರೂ.{lim} ಲಕ್ಷ KCC ಮಿತಿ ಬೇಕು, ಆದರೆ ಜಮೀನು ಅಡಮಾನ ಇಡಲು ಇಷ್ಟವಿಲ್ಲ.",
          "You are eligible as a farmer, but limits above Rs 1.6 lakh (Rs 3 lakh with tie-up) need land mortgage or a third-party guarantee as per myScheme; the bank must confirm current collateral rules.",
          "ರೈತರಾಗಿ ನೀವು ಅರ್ಹರು, ಆದರೆ ರೂ.1.6 ಲಕ್ಷಕ್ಕಿಂತ (ಟೈ-ಅಪ್ ಇದ್ದರೆ ರೂ.3 ಲಕ್ಷ) ಹೆಚ್ಚಿನ ಮಿತಿಗೆ ಜಮೀನು ಅಡಮಾನ ಅಥವಾ ಮೂರನೇ ವ್ಯಕ್ತಿಯ ಖಾತರಿ ಬೇಕು; ಪ್ರಸ್ತುತ ನಿಯಮವನ್ನು ಬ್ಯಾಂಕ್ ಖಚಿತಪಡಿಸಬೇಕು.",
          [ch("a", [6, 8, 10]), ch("lim", [4, 5])]),
    ])

# ---------------------------------------------------------------- 04 Soil Health Card
SCHEMES["shc"] = dict(
    name="Soil Health Card", name_kn="ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ", src="04_soil-health-card.md",
    docs_en="Varies by state; usually Aadhaar, RTC/Pahani survey number and mobile number (collected by the field agent)",
    docs_kn="ರಾಜ್ಯಕ್ಕನುಗುಣವಾಗಿ ಬದಲಾಗುತ್ತದೆ; ಸಾಮಾನ್ಯವಾಗಿ ಆಧಾರ್, ಪಹಣಿ/RTC ಸರ್ವೆ ನಂಬರ್ ಮತ್ತು ಮೊಬೈಲ್ ನಂಬರ್ (ಕ್ಷೇತ್ರ ಸಿಬ್ಬಂದಿ ಸಂಗ್ರಹಿಸುತ್ತಾರೆ)",
    apply_en="Raitha Samparka Kendra / Assistant Director of Agriculture office (District/Block Agriculture Officer); testing is free",
    apply_kn="ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ / ಸಹಾಯಕ ಕೃಷಿ ನಿರ್ದೇಶಕರ ಕಚೇರಿ (ಜಿಲ್ಲಾ/ತಾಲ್ಲೂಕು ಕೃಷಿ ಅಧಿಕಾರಿ); ಪರೀಕ್ಷೆ ಉಚಿತ",
    note_en=GEN_NOTE_EN, note_kn=GEN_NOTE_KN,
    counts={E: 14, N: 5, V: 6},
    templates=[
        T("sh-e1", E, "I own {a} acres and want to know which fertiliser to use for {crop}. I want to get my soil tested.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. {crop_kn} ಬೆಳೆಗೆ ಯಾವ ಗೊಬ್ಬರ ಹಾಕಬೇಕು ಎಂದು ತಿಳಿಯಲು ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಬೇಕು.",
          "The Soil Health Card scheme applies to all farmers, and soil testing is free.",
          "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಯೋಜನೆ ಎಲ್ಲಾ ರೈತರಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ, ಮಣ್ಣು ಪರೀಕ್ಷೆ ಉಚಿತ.",
          [ACRES, CROPS_K]),
        T("sh-e2", E, "I am a tenant farmer cultivating {a} acres.",
          "ನಾನು {a} ಎಕರೆ ಕೃಷಿ ಮಾಡುವ ಗೇಣಿದಾರ ರೈತ.",
          "The scheme applies to all farmers; any farmer can apply through the agriculture office for the land they farm.",
          "ಯೋಜನೆ ಎಲ್ಲಾ ರೈತರಿಗೂ ಅನ್ವಯಿಸುತ್ತದೆ; ಯಾವುದೇ ರೈತರು ತಾವು ಕೃಷಿ ಮಾಡುವ ಜಮೀನಿಗೆ ಕೃಷಿ ಕಚೇರಿ ಮೂಲಕ ಅರ್ಜಿ ಹಾಕಬಹುದು.",
          [ACRES]),
        T("sh-e3", E, "I have only {small} acre of land. Is soil testing only for big farmers?",
          "ನನಗೆ ಕೇವಲ {small} ಎಕರೆ ಜಮೀನು ಇದೆ. ಮಣ್ಣು ಪರೀಕ್ಷೆ ದೊಡ್ಡ ರೈತರಿಗೆ ಮಾತ್ರವೇ?",
          "The scheme is for all farmers regardless of land size.",
          "ಜಮೀನಿನ ಗಾತ್ರ ಏನೇ ಇರಲಿ, ಯೋಜನೆ ಎಲ್ಲಾ ರೈತರಿಗೂ ಇದೆ.",
          [ch("small", [0.5, 0.75])]),
        T("sh-e4", E, "The village agent asked whether I want soil testing for my {a} acres, but I am worried about the fee.",
          "ನನ್ನ {a} ಎಕರೆಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಬೇಕಾ ಎಂದು ಹಳ್ಳಿಯ ಸಿಬ್ಬಂದಿ ಕೇಳಿದರು, ಆದರೆ ಶುಲ್ಕದ ಬಗ್ಗೆ ಚಿಂತೆ ಇದೆ.",
          "All farmers are eligible and the soil test and card are free of cost under the scheme.",
          "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು, ಯೋಜನೆಯಡಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮತ್ತು ಚೀಟಿ ಸಂಪೂರ್ಣ ಉಚಿತ.",
          [ACRES]),
        T("sh-n1", N, "I am not a farmer. I want the soil of my house garden in the city tested under the soil health card scheme.",
          "ನಾನು ರೈತನಲ್ಲ. ನಗರದಲ್ಲಿರುವ ನನ್ನ ಮನೆಯ ಕೈತೋಟದ ಮಣ್ಣನ್ನು ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಯೋಜನೆಯಲ್ಲಿ ಪರೀಕ್ಷಿಸಬೇಕು.",
          "The Soil Health Card is for farmers and their farm land; a house garden in the city is not covered.",
          "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ರೈತರು ಮತ್ತು ಅವರ ಕೃಷಿ ಜಮೀನಿಗೆ ಮಾತ್ರ; ನಗರದ ಮನೆಯ ಕೈತೋಟ ಒಳಪಡುವುದಿಲ್ಲ.",
          []),
        T("sh-n2", N, "I am a fertiliser dealer with no farmland. I want soil health cards issued in my name to show customers.",
          "ನಾನು ಗೊಬ್ಬರ ವ್ಯಾಪಾರಿ, ನನಗೆ ಕೃಷಿ ಜಮೀನು ಇಲ್ಲ. ಗ್ರಾಹಕರಿಗೆ ತೋರಿಸಲು ನನ್ನ ಹೆಸರಿನಲ್ಲಿ ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಬೇಕು.",
          "Soil Health Cards are issued to farmers for their own farm land; a dealer without farmland does not qualify.",
          "ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿಯನ್ನು ರೈತರಿಗೆ ಅವರ ಜಮೀನಿಗೆ ನೀಡಲಾಗುತ್ತದೆ; ಕೃಷಿ ಜಮೀನು ಇಲ್ಲದ ವ್ಯಾಪಾರಿಗೆ ಸಿಗುವುದಿಲ್ಲ.",
          []),
        T("sh-v1", V, "I asked for soil testing on my {a} acres, but the officer said he must first check whether our village is in this year's state action plan.",
          "ನನ್ನ {a} ಎಕರೆಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಕೇಳಿದೆ, ಆದರೆ ನಮ್ಮ ಹಳ್ಳಿ ಈ ವರ್ಷದ ರಾಜ್ಯ ಕ್ರಿಯಾ ಯೋಜನೆಯಲ್ಲಿ ಇದೆಯೇ ಎಂದು ಮೊದಲು ನೋಡಬೇಕು ಎಂದು ಅಧಿಕಾರಿ ಹೇಳಿದರು.",
          "Card generation depends on whether your village is in this year's State Annual Action Plan; the officer must confirm.",
          "ನಿಮ್ಮ ಹಳ್ಳಿ ಈ ವರ್ಷದ ರಾಜ್ಯ ವಾರ್ಷಿಕ ಕ್ರಿಯಾ ಯೋಜನೆಯಲ್ಲಿದ್ದರೆ ಮಾತ್ರ ಚೀಟಿ ತಯಾರಾಗುತ್ತದೆ; ಅಧಿಕಾರಿ ಖಚಿತಪಡಿಸಬೇಕು.",
          [ACRES]),
        T("sh-v2", V, "I want the soil of my {a} acres tested for heavy metals and pesticide residue, not just nutrients.",
          "ನನ್ನ {a} ಎಕರೆಯ ಮಣ್ಣಿನಲ್ಲಿ ಪೋಷಕಾಂಶ ಮಾತ್ರವಲ್ಲ, ಭಾರ ಲೋಹ ಮತ್ತು ಕೀಟನಾಶಕ ಉಳಿಕೆಯನ್ನೂ ಪರೀಕ್ಷಿಸಬೇಕು.",
          "The card covers 12 parameters (N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC); other tests are not listed and must be checked with the soil testing lab.",
          "ಚೀಟಿಯಲ್ಲಿ 12 ಅಂಶಗಳು ಮಾತ್ರ (N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC); ಬೇರೆ ಪರೀಕ್ಷೆಗಳು ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ, ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯದಲ್ಲಿ ವಿಚಾರಿಸಬೇಕು.",
          [ACRES],
          ask_en="Can this be done under the Soil Health Card scheme?", ask_kn="ಇದು ಮಣ್ಣು ಆರೋಗ್ಯ ಚೀಟಿ ಯೋಜನೆಯಲ್ಲಿ ಸಾಧ್ಯವೇ?"),
    ])

# ---------------------------------------------------------------- 05 PMKSY-PDMC
SCHEMES["pmksy-pdmc"] = dict(
    name="PMKSY Per Drop More Crop (drip/sprinkler subsidy)", name_kn="ಪ್ರತಿ ಹನಿಗೆ ಹೆಚ್ಚು ಬೆಳೆ (ಹನಿ/ತುಂತುರು ನೀರಾವರಿ ಸಹಾಯಧನ)", src="05_pmksy-per-drop-more-crop.md",
    docs_en="Aadhaar, bank account details, address proof, passport photo, caste certificate (if applicable), land record (RTC/Pahani)",
    docs_kn="ಆಧಾರ್, ಬ್ಯಾಂಕ್ ಖಾತೆ ವಿವರ, ವಿಳಾಸ ದಾಖಲೆ, ಪಾಸ್‌ಪೋರ್ಟ್ ಫೋಟೋ, ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ (ಅನ್ವಯಿಸಿದರೆ), ಜಮೀನು ದಾಖಲೆ (ಪಹಣಿ/RTC)",
    apply_en="Raitha Samparka Kendra / Assistant Director of Agriculture (Horticulture Department for horticulture crops); Kisan Call Centre 1800-180-1551",
    apply_kn="ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ / ಸಹಾಯಕ ಕೃಷಿ ನಿರ್ದೇಶಕರು (ತೋಟಗಾರಿಕೆ ಬೆಳೆಗಳಿಗೆ ತೋಟಗಾರಿಕೆ ಇಲಾಖೆ); ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551",
    note_en="Karnataka may add a state top-up to the subsidy; " + GEN_NOTE_EN,
    note_kn="ಕರ್ನಾಟಕ ರಾಜ್ಯ ಹೆಚ್ಚುವರಿ ಸಹಾಯಧನ ನೀಡಬಹುದು; " + GEN_NOTE_KN,
    counts={E: 10, N: 10, V: 5},
    templates=[
        T("pd-e1", E, "I have {a} acres of {crop} and want drip irrigation. I have Aadhaar and a bank account, and I will buy a BIS-marked system.",
          "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ {crop_kn} ಇದೆ, ಹನಿ ನೀರಾವರಿ ಬೇಕು. ಆಧಾರ್ ಮತ್ತು ಬ್ಯಾಂಕ್ ಖಾತೆ ಇದೆ, BIS ಗುರುತಿನ ಉಪಕರಣವನ್ನೇ ಖರೀದಿಸುತ್ತೇನೆ.",
          "All farmers are eligible; as a small/marginal farmer you get the higher subsidy (55% central pattern), paid by DBT.",
          "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು; ಸಣ್ಣ/ಅತಿಸಣ್ಣ ರೈತರಾಗಿ ನಿಮಗೆ ಹೆಚ್ಚಿನ ಸಹಾಯಧನ (ಕೇಂದ್ರ ಮಾದರಿ 55%) DBT ಮೂಲಕ ಸಿಗುತ್ತದೆ.",
          [ch("a", [1, 2, 3, 4]), HORTI]),
        T("pd-e2", E, "I have {a} acres and want to install sprinklers. I have Aadhaar and will use an approved company.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ, ತುಂತುರು ನೀರಾವರಿ ಅಳವಡಿಸಬೇಕು. ಆಧಾರ್ ಇದೆ, ಅನುಮೋದಿತ ಕಂಪನಿಯಿಂದಲೇ ಹಾಕಿಸುತ್ತೇನೆ.",
          "All farmers are eligible; farmers above small/marginal size get the 45% central subsidy pattern, up to 5 hectares.",
          "ಎಲ್ಲಾ ರೈತರೂ ಅರ್ಹರು; ಸಣ್ಣ/ಅತಿಸಣ್ಣ ವರ್ಗಕ್ಕಿಂತ ಹೆಚ್ಚು ಜಮೀನಿನ ರೈತರಿಗೆ 5 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ ಕೇಂದ್ರ ಮಾದರಿ 45% ಸಹಾಯಧನ.",
          [ch("a", [7, 8, 10, 11])]),
        T("pd-e3", E, "I have {a} acres of sugarcane and want drip on the entire area. I have Aadhaar and will buy a BIS-marked system.",
          "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಕಬ್ಬು ಇದೆ, ಪೂರ್ತಿ ಜಮೀನಿಗೆ ಹನಿ ನೀರಾವರಿ ಬೇಕು. ಆಧಾರ್ ಇದೆ, BIS ಗುರುತಿನ ಉಪಕರಣ ಖರೀದಿಸುತ್ತೇನೆ.",
          "You are eligible, but the subsidy is limited to 5 hectares (about 12.4 acres) per beneficiary.",
          "ನೀವು ಅರ್ಹರು, ಆದರೆ ಸಹಾಯಧನ ಪ್ರತಿ ಫಲಾನುಭವಿಗೆ 5 ಹೆಕ್ಟೇರ್ (ಸುಮಾರು 12.4 ಎಕರೆ) ವರೆಗೆ ಮಾತ್ರ.",
          [ch("a", [15, 18, 20])]),
        T("pd-n1", N, "I don't have an Aadhaar card yet. I want drip irrigation subsidy for my {a} acres.",
          "ನನಗೆ ಇನ್ನೂ ಆಧಾರ್ ಕಾರ್ಡ್ ಇಲ್ಲ. ನನ್ನ {a} ಎಕರೆಗೆ ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನ ಬೇಕು.",
          "Aadhaar is mandatory because the subsidy is paid only by DBT; you can apply after getting Aadhaar.",
          "ಸಹಾಯಧನ DBT ಮೂಲಕ ಮಾತ್ರ ಬರುವುದರಿಂದ ಆಧಾರ್ ಕಡ್ಡಾಯ; ಆಧಾರ್ ಪಡೆದ ನಂತರ ಅರ್ಜಿ ಹಾಕಬಹುದು.",
          [ACRES]),
        T("pd-n2", N, "A local shop is selling a cheap drip kit without a BIS mark. I want the subsidy for that kit for my {a} acres.",
          "ಸ್ಥಳೀಯ ಅಂಗಡಿಯಲ್ಲಿ BIS ಗುರುತು ಇಲ್ಲದ ಕಡಿಮೆ ಬೆಲೆಯ ಹನಿ ನೀರಾವರಿ ಕಿಟ್ ಸಿಗುತ್ತಿದೆ. ನನ್ನ {a} ಎಕರೆಗೆ ಆ ಕಿಟ್‌ಗೆ ಸಹಾಯಧನ ಬೇಕು.",
          "Subsidy is given only for BIS-marked systems and components.",
          "BIS ಗುರುತಿನ ಉಪಕರಣಗಳಿಗೆ ಮಾತ್ರ ಸಹಾಯಧನ ಸಿಗುತ್ತದೆ.",
          [ACRES]),
        T("pd-n3", N, "I got subsidised drip irrigation on these same {a} acres {y} years ago under PMKSY. Now I want a new system with subsidy.",
          "{y} ವರ್ಷಗಳ ಹಿಂದೆ ಇದೇ {a} ಎಕರೆಗೆ PMKSY ಯಲ್ಲಿ ಸಹಾಯಧನದ ಹನಿ ನೀರಾವರಿ ಪಡೆದಿದ್ದೆ. ಈಗ ಹೊಸ ವ್ಯವಸ್ಥೆಗೆ ಮತ್ತೆ ಸಹಾಯಧನ ಬೇಕು.",
          "Micro-irrigation subsidy on the same land is allowed only once every 7 years under PM-RKVY-PDMC.",
          "PM-RKVY-PDMC ಯಡಿ ಒಂದೇ ಜಮೀನಿಗೆ ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ ಸಹಾಯಧನ 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಮಾತ್ರ.",
          [ACRES, ch("y", [2, 3, 4, 5])]),
        T("pd-v1", V, "I got a drip subsidy on this land a long time ago but don't remember the year. I want a new drip system for my {a} acres.",
          "ಈ ಜಮೀನಿಗೆ ಬಹಳ ಹಿಂದೆ ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನ ಪಡೆದಿದ್ದೆ, ಯಾವ ವರ್ಷ ಅಂತ ನೆನಪಿಲ್ಲ. ನನ್ನ {a} ಎಕರೆಗೆ ಹೊಸ ಹನಿ ವ್ಯವಸ್ಥೆ ಬೇಕು.",
          "Subsidy is allowed once in 7 years for the same land; the year of the earlier subsidy must be checked.",
          "ಒಂದೇ ಜಮೀನಿಗೆ 7 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಮಾತ್ರ ಸಹಾಯಧನ; ಹಿಂದಿನ ಸಹಾಯಧನದ ವರ್ಷವನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES]),
        T("pd-v2", V, "I cultivate {a} acres that are still in my mother's name. I want drip irrigation subsidy.",
          "ನಾನು ಕೃಷಿ ಮಾಡುವ {a} ಎಕರೆ ಇನ್ನೂ ನನ್ನ ತಾಯಿಯ ಹೆಸರಿನಲ್ಲಿದೆ. ಹನಿ ನೀರಾವರಿ ಸಹಾಯಧನ ಬೇಕು.",
          "Proof of agricultural land is required; whether you can apply for land in another family member's name must be checked with the department.",
          "ಕೃಷಿ ಜಮೀನಿನ ದಾಖಲೆ ಕಡ್ಡಾಯ; ಕುಟುಂಬದ ಬೇರೆಯವರ ಹೆಸರಿನ ಜಮೀನಿಗೆ ನೀವು ಅರ್ಜಿ ಹಾಕಬಹುದೇ ಎಂದು ಇಲಾಖೆಯಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES]),
    ])

# ---------------------------------------------------------------- 06 PM-KUSUM
SCHEMES["pm-kusum"] = dict(
    name="PM-KUSUM (solar pumps)", name_kn="ಪಿಎಂ-ಕುಸುಮ್ (ಸೋಲಾರ್ ಪಂಪ್)", src="06_pm-kusum.md",
    docs_en="To confirm with the state agency; usually Aadhaar, RTC/Pahani, bank passbook, photo, and for Component C the pump's electricity connection (RR number)",
    docs_kn="ರಾಜ್ಯ ಸಂಸ್ಥೆಯಲ್ಲಿ ಖಚಿತಪಡಿಸಿ; ಸಾಮಾನ್ಯವಾಗಿ ಆಧಾರ್, ಪಹಣಿ/RTC, ಬ್ಯಾಂಕ್ ಪಾಸ್‌ಬುಕ್, ಫೋಟೋ, ಘಟಕ-ಸಿ ಗೆ ಪಂಪ್‌ನ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ (RR ಸಂಖ್ಯೆ)",
    apply_en="Karnataka's state implementing agency only (see 'State Portals' on pmkusum.mnre.gov.in); helpline 1800-180-3333",
    apply_kn="ಕರ್ನಾಟಕದ ರಾಜ್ಯ ಅನುಷ್ಠಾನ ಸಂಸ್ಥೆ ಮೂಲಕ ಮಾತ್ರ (pmkusum.mnre.gov.in ನಲ್ಲಿ 'State Portals' ನೋಡಿ); ಸಹಾಯವಾಣಿ 1800-180-3333",
    note_en="Never pay registration fees on unofficial PM-KUSUM websites; apply only through the state agency. " + GEN_NOTE_EN,
    note_kn="ಅನಧಿಕೃತ ಪಿಎಂ-ಕುಸುಮ್ ವೆಬ್‌ಸೈಟ್‌ಗಳಲ್ಲಿ ನೋಂದಣಿ ಶುಲ್ಕ ಕಟ್ಟಬೇಡಿ; ರಾಜ್ಯ ಸಂಸ್ಥೆ ಮೂಲಕ ಮಾತ್ರ ಅರ್ಜಿ ಹಾಕಿ. " + GEN_NOTE_KN,
    counts={E: 10, N: 10, V: 5},
    templates=[
        T("ku-e1", E, "I use a diesel pump on my {a} acres and there is no electricity line to my farm. I want a {hp} HP solar pump and can pay my 40% share.",
          "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಡೀಸೆಲ್ ಪಂಪ್ ಬಳಸುತ್ತೇನೆ, ಜಮೀನಿಗೆ ವಿದ್ಯುತ್ ಲೈನ್ ಇಲ್ಲ. {hp} HP ಸೋಲಾರ್ ಪಂಪ್ ಬೇಕು, ನನ್ನ 40% ಪಾಲು ಕಟ್ಟಲು ಸಿದ್ಧ.",
          "Component B covers standalone solar pumps up to 7.5 HP for individual farmers in off-grid areas; you pay 40%, the Centre and State 30% each.",
          "ಘಟಕ-ಬಿ ಯಡಿ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಪ್ರದೇಶದ ರೈತರಿಗೆ 7.5 HP ವರೆಗಿನ ಸ್ವತಂತ್ರ ಸೋಲಾರ್ ಪಂಪ್; ನೀವು 40%, ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ತಲಾ 30%.",
          [ACRES, ch("hp", [3, 5, 7.5])]),
        T("ku-e2", E, "I have a {hp} HP grid-connected borewell pump with an RR number in my name. I want to solarise it.",
          "ನನ್ನ ಹೆಸರಿನಲ್ಲಿ RR ಸಂಖ್ಯೆ ಇರುವ {hp} HP ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಕೊಳವೆಬಾವಿ ಪಂಪ್ ಇದೆ. ಅದನ್ನು ಸೋಲಾರ್‌ಗೆ ಬದಲಾಯಿಸಬೇಕು.",
          "Component C solarises existing grid-connected pumps up to 7.5 HP, and individual farmers are eligible.",
          "ಘಟಕ-ಸಿ ಯಡಿ ಈಗಿರುವ 7.5 HP ವರೆಗಿನ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ಗಳನ್ನು ಸೋಲಾರ್ ಮಾಡಲಾಗುತ್ತದೆ, ವೈಯಕ್ತಿಕ ರೈತರು ಅರ್ಹರು.",
          [ch("hp", [3, 5, 7.5])]),
        T("ku-e3", E, "I have {a} acres of barren land {km} km from the electricity sub-station. I want to set up a solar power plant and sell power to the ESCOM.",
          "ವಿದ್ಯುತ್ ಉಪಕೇಂದ್ರದಿಂದ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನು ಇದೆ. ಸೋಲಾರ್ ವಿದ್ಯುತ್ ಘಟಕ ಹಾಕಿ ಎಸ್ಕಾಂಗೆ ವಿದ್ಯುತ್ ಮಾರಬೇಕು.",
          "Component A lets farmers set up 500 kW to 2 MW plants on barren land within 5 km of a sub-station; the DISCOM buys the power.",
          "ಘಟಕ-ಎ ಯಡಿ ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿನ ಬಂಜರು ಜಮೀನಿನಲ್ಲಿ 500 kW ನಿಂದ 2 MW ಘಟಕ ಹಾಕಬಹುದು; ವಿದ್ಯುತ್ತನ್ನು ಎಸ್ಕಾಂ ಖರೀದಿಸುತ್ತದೆ.",
          [ch("a", [4, 5, 8]), ch("km", [1, 2, 3, 4])]),
        T("ku-e4", E, "Our Farmer Producer Organisation has {a} acres of fallow land {km} km from a sub-station.",
          "ನಮ್ಮ ರೈತ ಉತ್ಪಾದಕ ಸಂಸ್ಥೆಗೆ (FPO) ಉಪಕೇಂದ್ರದಿಂದ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿ {a} ಎಕರೆ ಪಾಳು ಜಮೀನು ಇದೆ.",
          "FPOs are eligible under Component A, and the land is within 5 km of a sub-station.",
          "ಘಟಕ-ಎ ಯಡಿ FPO ಗಳು ಅರ್ಹ, ಜಮೀನು ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿದೆ.",
          [ch("a", [5, 6, 10]), ch("km", [2, 3])],
          ask_en="Can our FPO set up a solar plant under PM-KUSUM?", ask_kn="ನಮ್ಮ FPO ಪಿಎಂ-ಕುಸುಮ್‌ನಲ್ಲಿ ಸೋಲಾರ್ ಘಟಕ ಹಾಕಬಹುದಾ?"),
        T("ku-n1", N, "I have {a} acres of barren land, but the nearest sub-station is {km} km away. I want to set up a solar power plant under Component A.",
          "ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನು ಇದೆ, ಆದರೆ ಹತ್ತಿರದ ಉಪಕೇಂದ್ರ {km} ಕಿ.ಮೀ. ದೂರದಲ್ಲಿದೆ. ಘಟಕ-ಎ ಯಲ್ಲಿ ಸೋಲಾರ್ ವಿದ್ಯುತ್ ಘಟಕ ಹಾಕಬೇಕು.",
          "Component A requires the land to be within 5 km of the nearest electricity sub-station.",
          "ಘಟಕ-ಎ ಗೆ ಜಮೀನು ಹತ್ತಿರದ ವಿದ್ಯುತ್ ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿರಬೇಕು.",
          [ch("a", [4, 6, 8]), ch("km", [8, 12, 15])]),
        T("ku-n2", N, "My farm pump is already connected to the electricity grid. I want a standalone off-grid solar pump under Component B.",
          "ನನ್ನ ಜಮೀನಿನ ಪಂಪ್‌ಗೆ ಈಗಾಗಲೇ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇದೆ. ಘಟಕ-ಬಿ ಯಲ್ಲಿ ಸ್ವತಂತ್ರ ಆಫ್-ಗ್ರಿಡ್ ಸೋಲಾರ್ ಪಂಪ್ ಬೇಕು.",
          "Component B is for off-grid areas and replacing diesel pumps; for a grid-connected pump, Component C (solarisation) applies instead.",
          "ಘಟಕ-ಬಿ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಲ್ಲದ ಪ್ರದೇಶ ಮತ್ತು ಡೀಸೆಲ್ ಪಂಪ್ ಬದಲಿಗೆ; ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್‌ಗೆ ಘಟಕ-ಸಿ (ಸೋಲಾರೀಕರಣ) ಅನ್ವಯಿಸುತ್ತದೆ.",
          []),
        T("ku-n3", N, "I don't have any pump or electricity connection on my {a} acres yet. I want to apply under Component C.",
          "ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಇನ್ನೂ ಯಾವ ಪಂಪ್ ಅಥವಾ ವಿದ್ಯುತ್ ಸಂಪರ್ಕವೂ ಇಲ್ಲ. ಘಟಕ-ಸಿ ಯಲ್ಲಿ ಅರ್ಜಿ ಹಾಕಬೇಕು.",
          "Component C is only for solarising an existing grid-connected pump.",
          "ಘಟಕ-ಸಿ ಈಗಾಗಲೇ ಇರುವ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಪಂಪ್ ಅನ್ನು ಸೋಲಾರ್ ಮಾಡಲು ಮಾತ್ರ.",
          [ACRES]),
        T("ku-n4", N, "I want to put normal ground-mounted solar panels on my {a} acres of irrigated farmland under Component A and stop farming there.",
          "ನನ್ನ {a} ಎಕರೆ ನೀರಾವರಿ ಕೃಷಿ ಜಮೀನಿನಲ್ಲಿ ಘಟಕ-ಎ ಯಡಿ ನೆಲದ ಮೇಲೆ ಸಾಮಾನ್ಯ ಸೋಲಾರ್ ಪ್ಯಾನೆಲ್ ಹಾಕಿ, ಅಲ್ಲಿ ಕೃಷಿ ನಿಲ್ಲಿಸಬೇಕು ಅಂತಿದ್ದೇನೆ.",
          "On agricultural land, Component A allows only raised (stilt) structures with spacing so that farming continues; regular plants are meant for barren or uncultivable land.",
          "ಕೃಷಿ ಜಮೀನಿನಲ್ಲಿ ಘಟಕ-ಎ ಯಡಿ ಕೃಷಿ ಮುಂದುವರಿಯುವಂತೆ ಎತ್ತರದ (ಸ್ಟಿಲ್ಟ್) ರಚನೆ ಮತ್ತು ಅಂತರದೊಂದಿಗೆ ಮಾತ್ರ ಅವಕಾಶ; ಸಾಮಾನ್ಯ ಘಟಕಗಳು ಬಂಜರು ಜಮೀನಿಗೆ.",
          [ch("a", [4, 5, 6])]),
        T("ku-v1", V, "I want a solar pump for my {a} acres, but I don't know whether my farm counts as off-grid or grid-connected.",
          "ನನ್ನ {a} ಎಕರೆಗೆ ಸೋಲಾರ್ ಪಂಪ್ ಬೇಕು, ಆದರೆ ನನ್ನ ಜಮೀನು ಆಫ್-ಗ್ರಿಡ್ ಎಂದು ಪರಿಗಣಿಸುತ್ತಾರೋ ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ ಎಂದೋ ಗೊತ್ತಿಲ್ಲ.",
          "Component B (off-grid) or C (grid-connected) depends on your pump's connection; this must be checked with the state agency.",
          "ಘಟಕ-ಬಿ (ಆಫ್-ಗ್ರಿಡ್) ಅಥವಾ ಸಿ (ವಿದ್ಯುತ್ ಸಂಪರ್ಕಿತ) ಎಂಬುದು ಪಂಪ್‌ನ ಸಂಪರ್ಕವನ್ನು ಅವಲಂಬಿಸಿದೆ; ರಾಜ್ಯ ಸಂಸ್ಥೆಯಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES]),
        T("ku-v2", V, "I have {a} acres of barren land and want to set up a solar plant, but I don't know how far the nearest sub-station is.",
          "ನನ್ನ {a} ಎಕರೆ ಬಂಜರು ಜಮೀನಿನಲ್ಲಿ ಸೋಲಾರ್ ಘಟಕ ಹಾಕಬೇಕು, ಆದರೆ ಹತ್ತಿರದ ಉಪಕೇಂದ್ರ ಎಷ್ಟು ದೂರ ಇದೆ ಗೊತ್ತಿಲ್ಲ.",
          "Component A requires land within 5 km of a sub-station; the distance must be checked.",
          "ಘಟಕ-ಎ ಗೆ ಜಮೀನು ಉಪಕೇಂದ್ರದಿಂದ 5 ಕಿ.ಮೀ. ಒಳಗಿರಬೇಕು; ದೂರವನ್ನು ಪರಿಶೀಲಿಸಬೇಕು.",
          [ch("a", [4, 6])]),
        T("ku-v3", V, "A website asked me to pay a Rs 5,000 registration fee online to get a PM-KUSUM solar pump for my {a} acres.",
          "ನನ್ನ {a} ಎಕರೆಗೆ ಪಿಎಂ-ಕುಸುಮ್ ಸೋಲಾರ್ ಪಂಪ್ ಕೊಡಿಸಲು ಒಂದು ವೆಬ್‌ಸೈಟ್ ರೂ.5,000 ನೋಂದಣಿ ಶುಲ್ಕ ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ಕಟ್ಟಲು ಕೇಳಿದೆ.",
          "PM-KUSUM is implemented only by the State Government agency; do not pay on unofficial websites. Your eligibility (Component B or C) must be checked with the state agency.",
          "ಪಿಎಂ-ಕುಸುಮ್ ರಾಜ್ಯ ಸರ್ಕಾರದ ಸಂಸ್ಥೆ ಮೂಲಕ ಮಾತ್ರ ಜಾರಿ; ಅನಧಿಕೃತ ವೆಬ್‌ಸೈಟ್‌ಗಳಲ್ಲಿ ಹಣ ಕಟ್ಟಬೇಡಿ. ನಿಮ್ಮ ಅರ್ಹತೆಯನ್ನು (ಘಟಕ-ಬಿ ಅಥವಾ ಸಿ) ರಾಜ್ಯ ಸಂಸ್ಥೆಯಲ್ಲಿ ಪರಿಶೀಲಿಸಬೇಕು.",
          [ACRES],
          ask_en="Should I pay? Am I eligible?", ask_kn="ಹಣ ಕಟ್ಟಬೇಕಾ? ನನಗೆ ಅರ್ಹತೆ ಇದೆಯೇ?"),
    ])

# ---------------------------------------------------------------- 07 Krishi Bhagya
SCHEMES["krishi-bhagya"] = dict(
    name="Krishi Bhagya", name_kn="ಕೃಷಿ ಭಾಗ್ಯ", src="07_krishi-bhagya.md",
    docs_en="Form-1 with Aadhaar, RTC/Pahani of the survey number, bank passbook, photo, caste certificate (SC/ST)",
    docs_kn="ನಮೂನೆ-1 ಜೊತೆಗೆ ಆಧಾರ್, ಸರ್ವೆ ನಂಬರ್‌ನ ಪಹಣಿ/RTC, ಬ್ಯಾಂಕ್ ಪಾಸ್‌ಬುಕ್, ಫೋಟೋ, ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ (ಪ.ಜಾ/ಪ.ಪಂ)",
    apply_en="Nearest Raitha Samparka Kendra (application registered on K-KISAN; selection by seniority)",
    apply_kn="ಹತ್ತಿರದ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (K-KISAN ನಲ್ಲಿ ನೋಂದಣಿ; ಜೇಷ್ಠತೆಯ ಆಧಾರದ ಮೇಲೆ ಆಯ್ಕೆ)",
    note_en="Selection depends on available grant and seniority; " + GEN_NOTE_EN,
    note_kn="ಆಯ್ಕೆ ಲಭ್ಯ ಅನುದಾನ ಮತ್ತು ಜೇಷ್ಠತೆಯ ಮೇಲೆ ಅವಲಂಬಿತ; " + GEN_NOTE_KN,
    counts={E: 10, N: 10, V: 5},
    templates=[
        T("kb-e1", E, "I have {a} acres of rain-fed land in one survey number. We have never received a farm pond under any scheme. I want a farm pond with polythene lining.",
          "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ನನ್ನ {a} ಎಕರೆ ಮಳೆಯಾಶ್ರಿತ ಜಮೀನು ಇದೆ. ಯಾವ ಯೋಜನೆಯಲ್ಲೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ. ಪಾಲಿಥೀನ್ ಹೊದಿಕೆಯ ಕೃಷಿ ಹೊಂಡ ಬೇಕು.",
          "You have at least 1 acre in one survey number and no earlier farm pond, so you are eligible (80% subsidy for general farmers).",
          "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದೆ ಮತ್ತು ಹಿಂದೆ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ, ಆದ್ದರಿಂದ ನೀವು ಅರ್ಹರು (ಸಾಮಾನ್ಯ ವರ್ಗಕ್ಕೆ 80% ಸಹಾಯಧನ).",
          [ch("a", [1.5, 2, 3, 4])]),
        T("kb-e2", E, "I belong to the {cat} community and own {a} acres in one survey number. I have never got a farm pond.",
          "ನಾನು {cat_kn} ಸಮುದಾಯಕ್ಕೆ ಸೇರಿದ್ದೇನೆ, ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ {a} ಎಕರೆ ಇದೆ. ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
          "You meet the land rule and have no earlier pond; SC/ST farmers get 90% subsidy on the farm pond components.",
          "ಜಮೀನಿನ ನಿಯಮ ಪೂರೈಸುತ್ತೀರಿ, ಹಿಂದೆ ಹೊಂಡ ಪಡೆದಿಲ್ಲ; ಪ.ಜಾ/ಪ.ಪಂ ರೈತರಿಗೆ ಕೃಷಿ ಹೊಂಡ ಘಟಕಗಳಿಗೆ 90% ಸಹಾಯಧನ.",
          [ch("a", [1.2, 1.5, 2.5]), [{"cat": "Scheduled Caste", "cat_kn": "ಪರಿಶಿಷ್ಟ ಜಾತಿ"},
                                       {"cat": "Scheduled Tribe", "cat_kn": "ಪರಿಶಿಷ್ಟ ಪಂಗಡ"}]]),
        T("kb-e3", E, "I have only 0.5 acre, but rainwater from neighbouring land flows into it. The total catchment area including my land is about {c} acres. I have never got a farm pond.",
          "ನನಗೆ ಕೇವಲ 0.5 ಎಕರೆ ಇದೆ, ಆದರೆ ಪಕ್ಕದ ಜಮೀನಿನ ಮಳೆನೀರು ಇದಕ್ಕೆ ಹರಿದು ಬರುತ್ತದೆ. ನನ್ನ ಜಮೀನು ಸೇರಿ ಒಟ್ಟು ಜಲಾನಯನ ಪ್ರದೇಶ ಸುಮಾರು {c} ಎಕರೆ. ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
          "A 0.5-acre farmer can get a small pond (10x10x3 m or 12x12x3 m) if the total catchment including their land is at least 1 acre.",
          "0.5 ಎಕರೆ ಇರುವ ರೈತರಿಗೆ, ಅವರ ಜಮೀನು ಸೇರಿ ಒಟ್ಟು ಜಲಾನಯನ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದ್ದರೆ ಸಣ್ಣ ಹೊಂಡ (10x10x3 ಮೀ ಅಥವಾ 12x12x3 ಮೀ) ಸಿಗುತ್ತದೆ.",
          [ch("c", [1.2, 1.5, 2])]),
        T("kb-e4", E, "My {a} acres are in two survey numbers right next to each other, forming one block. I have never got a farm pond.",
          "ನನ್ನ {a} ಎಕರೆ ಪಕ್ಕಪಕ್ಕದ ಎರಡು ಸರ್ವೆ ನಂಬರ್‌ಗಳಲ್ಲಿ ಒಂದೇ ಕಡೆ ಇದೆ. ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
          "The rule allows at least 1 acre across more than one survey number if the land is in one contiguous place (confirmed at field pre-inspection).",
          "ಜಮೀನು ಒಂದೇ ಕಡೆ ಇದ್ದರೆ ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಸರ್ವೆ ನಂಬರ್ ಸೇರಿ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇದ್ದರೂ ಸಾಕು (ಕ್ಷೇತ್ರ ಪರಿಶೀಲನೆಯಲ್ಲಿ ದೃಢೀಕರಿಸಲಾಗುತ್ತದೆ).",
          [ch("a", [1.2, 1.5, 1.8])]),
        T("kb-n1", N, "I got a farm pond under Krishi Bhagya in {yr}. Now I want another farm pond on my {a} acres.",
          "{yr} ರಲ್ಲಿ ಕೃಷಿ ಭಾಗ್ಯ ಯೋಜನೆಯಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿದ್ದೆ. ಈಗ ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಇನ್ನೊಂದು ಹೊಂಡ ಬೇಕು.",
          "Farmers who already received a farm pond under Krishi Bhagya or any other scheme in earlier years are not eligible.",
          "ಹಿಂದಿನ ವರ್ಷಗಳಲ್ಲಿ ಕೃಷಿ ಭಾಗ್ಯ ಅಥವಾ ಬೇರೆ ಯಾವುದೇ ಯೋಜನೆಯಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಪಡೆದ ರೈತರು ಅರ್ಹರಲ್ಲ.",
          [ch("a", [2, 3, 5]), ch("yr", [2015, 2016, 2018, 2019])]),
        T("kb-n2", N, "A farm pond was dug on my land under MGNREGA in 2021. I want a new farm pond under Krishi Bhagya for my {a} acres.",
          "2021 ರಲ್ಲಿ ನರೇಗಾ ಯೋಜನೆಯಲ್ಲಿ ನನ್ನ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ತೆಗೆಯಲಾಗಿದೆ. ನನ್ನ {a} ಎಕರೆಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಹೊಸ ಹೊಂಡ ಬೇಕು.",
          "A farmer who already received a farm pond under any other scheme (including MGNREGA) is not eligible.",
          "ನರೇಗಾ ಸೇರಿದಂತೆ ಬೇರೆ ಯಾವುದೇ ಯೋಜನೆಯಲ್ಲಿ ಈಗಾಗಲೇ ಕೃಷಿ ಹೊಂಡ ಪಡೆದ ರೈತರು ಅರ್ಹರಲ್ಲ.",
          [ch("a", [2, 3])]),
        T("kb-n3", N, "I have only 0.5 acre. The total catchment area including my land is only about {c} acre.",
          "ನನಗೆ ಕೇವಲ 0.5 ಎಕರೆ ಇದೆ. ನನ್ನ ಜಮೀನು ಸೇರಿ ಒಟ್ಟು ಜಲಾನಯನ ಪ್ರದೇಶ ಸುಮಾರು {c} ಎಕರೆ ಮಾತ್ರ.",
          "With 0.5 acre, the total catchment must be at least 1 acre for a small pond; yours is less.",
          "0.5 ಎಕರೆ ಇದ್ದರೆ ಸಣ್ಣ ಹೊಂಡಕ್ಕೆ ಒಟ್ಟು ಜಲಾನಯನ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇರಬೇಕು; ನಿಮ್ಮದು ಅದಕ್ಕಿಂತ ಕಡಿಮೆ.",
          [ch("c", [0.5, 0.6, 0.8])]),
        T("kb-n4", N, "I have 0.4 acre in one survey number and 0.3 acre in another survey number about 2 km away.",
          "ಒಂದು ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ 0.4 ಎಕರೆ, ಸುಮಾರು 2 ಕಿ.ಮೀ. ದೂರದ ಇನ್ನೊಂದು ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ 0.3 ಎಕರೆ ಇದೆ.",
          "Each parcel is below 0.5 acre and they are not in one place; the minimum is 1 acre in one place (or 0.5 acre with a 1-acre catchment).",
          "ಪ್ರತಿ ತುಂಡು 0.5 ಎಕರೆಗಿಂತ ಕಡಿಮೆ, ಎರಡೂ ಒಂದೇ ಕಡೆ ಇಲ್ಲ; ಕನಿಷ್ಠ ಒಂದೇ ಕಡೆ 1 ಎಕರೆ (ಅಥವಾ 1 ಎಕರೆ ಜಲಾನಯನದೊಂದಿಗೆ 0.5 ಎಕರೆ) ಬೇಕು.",
          []),
        T("kb-n5", N, "I already got a diesel pump set under the farm mechanisation scheme. I have a farm pond on my {a} acres.",
          "ಕೃಷಿ ಯಾಂತ್ರೀಕರಣ ಯೋಜನೆಯಲ್ಲಿ ಈಗಾಗಲೇ ಡೀಸೆಲ್ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದಿದ್ದೇನೆ. ನನ್ನ {a} ಎಕರೆಯಲ್ಲಿ ಕೃಷಿ ಹೊಂಡ ಇದೆ.",
          "Farmers who already received a diesel/petrol/solar pump set under other department schemes are not given a pump set again under Krishi Bhagya.",
          "ಬೇರೆ ಇಲಾಖಾ ಯೋಜನೆಯಲ್ಲಿ ಡೀಸೆಲ್/ಪೆಟ್ರೋಲ್/ಸೋಲಾರ್ ಪಂಪ್‌ಸೆಟ್ ಪಡೆದ ರೈತರಿಗೆ ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಮತ್ತೆ ಪಂಪ್‌ಸೆಟ್ ಕೊಡುವುದಿಲ್ಲ.",
          [ch("a", [2, 3])],
          ask_en="Can I get the pump set component under Krishi Bhagya?", ask_kn="ಕೃಷಿ ಭಾಗ್ಯದಲ್ಲಿ ಪಂಪ್‌ಸೆಟ್ ಘಟಕ ನನಗೆ ಸಿಗುತ್ತದೆಯೇ?"),
        T("kb-v1", V, "I have only 0.5 acre. I don't know how big the catchment area around my land is. I have never got a farm pond.",
          "ನನಗೆ ಕೇವಲ 0.5 ಎಕರೆ ಇದೆ. ನನ್ನ ಜಮೀನಿನ ಸುತ್ತಲಿನ ಜಲಾನಯನ ಪ್ರದೇಶ ಎಷ್ಟು ಎಂದು ಗೊತ್ತಿಲ್ಲ. ಎಂದೂ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿಲ್ಲ.",
          "With 0.5 acre you need a total catchment of at least 1 acre; this must be checked at field inspection.",
          "0.5 ಎಕರೆ ಇದ್ದರೆ ಒಟ್ಟು ಜಲಾನಯನ ಕನಿಷ್ಠ 1 ಎಕರೆ ಇರಬೇಕು; ಕ್ಷೇತ್ರ ಪರಿಶೀಲನೆಯಲ್ಲಿ ಇದನ್ನು ನೋಡಬೇಕು.",
          []),
        T("kb-v2", V, "I inherited {a} acres in one survey number. My late father may have got a farm pond on this land long ago; I am not sure.",
          "ಒಂದೇ ಸರ್ವೆ ನಂಬರ್‌ನಲ್ಲಿ {a} ಎಕರೆ ನನಗೆ ಪಿತ್ರಾರ್ಜಿತವಾಗಿ ಬಂದಿದೆ. ದಿವಂಗತ ತಂದೆ ಬಹಳ ಹಿಂದೆ ಈ ಜಮೀನಿಗೆ ಕೃಷಿ ಹೊಂಡ ಪಡೆದಿದ್ದರೋ ಏನೋ, ಖಚಿತವಿಲ್ಲ.",
          "If a pond was already given on this land under any scheme, you are not eligible; check the K-KISAN records.",
          "ಈ ಜಮೀನಿಗೆ ಯಾವುದೇ ಯೋಜನೆಯಲ್ಲಿ ಈಗಾಗಲೇ ಹೊಂಡ ಕೊಟ್ಟಿದ್ದರೆ ನೀವು ಅರ್ಹರಲ್ಲ; K-KISAN ದಾಖಲೆ ಪರಿಶೀಲಿಸಬೇಕು.",
          [ch("a", [2, 3, 4])]),
    ])

# ---------------------------------------------------------------- 08 Raitha Siri
RS_CONT_EN = "but no Raitha Siri guidelines after 2024-25 are published, so check with the RSK whether the scheme runs this year."
RS_CONT_KN = "ಆದರೆ 2024-25 ರ ನಂತರದ ರೈತಸಿರಿ ಮಾರ್ಗಸೂಚಿ ಪ್ರಕಟವಾಗಿಲ್ಲ, ಈ ವರ್ಷ ಯೋಜನೆ ಇದೆಯೇ ಎಂದು ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ."
SCHEMES["raitha-siri"] = dict(
    name="Raitha Siri (millet incentive)", name_kn="ರೈತಸಿರಿ (ಸಿರಿಧಾನ್ಯ ಪ್ರೋತ್ಸಾಹಧನ)", src="08_raitha-siri.md",
    docs_en="No separate form; millet crop recorded in the Crop Survey, Aadhaar-linked bank account (FRUITS ID)",
    docs_kn="ಪ್ರತ್ಯೇಕ ಅರ್ಜಿ ಇಲ್ಲ; ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ಸಿರಿಧಾನ್ಯ ಬೆಳೆ ದಾಖಲು, ಆಧಾರ್ ಜೋಡಣೆಯ ಬ್ಯಾಂಕ್ ಖಾತೆ (FRUITS ID)",
    apply_en="Make sure the millet is recorded in the Crop Survey; contact your Raitha Samparka Kendra",
    apply_kn="ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ಸಿರಿಧಾನ್ಯ ದಾಖಲಾಗಿದೆಯೇ ನೋಡಿಕೊಳ್ಳಿ; ನಿಮ್ಮ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಸಂಪರ್ಕಿಸಿ",
    note_en="Latest published guidelines are for 2024-25 (Rs 10,000/ha, max 2 ha); " + GEN_NOTE_EN,
    note_kn="ಇತ್ತೀಚಿನ ಪ್ರಕಟಿತ ಮಾರ್ಗಸೂಚಿ 2024-25 ರದ್ದು (ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000, ಗರಿಷ್ಠ 2 ಹೆಕ್ಟೇರ್); " + GEN_NOTE_KN,
    counts={E: 0, N: 10, V: 15},
    templates=[
        T("rs-n1", N, "I grow {bad} on {ha} hectares and it is recorded in the crop survey.",
          "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {bad_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ.",
          "Raitha Siri (latest 2024-25 guidelines) covers only barnyard, foxtail, kodo, browntop, little and proso millets; {bad} is not included.",
          "ರೈತಸಿರಿ (ಇತ್ತೀಚಿನ 2024-25 ಮಾರ್ಗಸೂಚಿ) ಊದಲು, ನವಣೆ, ಹಾರಕ, ಕೊರಲೆ, ಸಾಮೆ, ಬರಗು ಸಿರಿಧಾನ್ಯಗಳಿಗೆ ಮಾತ್ರ; {bad_kn} ಸೇರಿಲ್ಲ.",
          [ch("ha", [1, 1.5, 2]), [{"bad": "ragi", "bad_kn": "ರಾಗಿ"}, {"bad": "jowar", "bad_kn": "ಜೋಳ"},
                                    {"bad": "maize", "bad_kn": "ಮೆಕ್ಕೆಜೋಳ"}, {"bad": "bajra", "bad_kn": "ಸಜ್ಜೆ"}]]),
        T("rs-n2", N, "I grow {mil} on {ha} hectares, and this year I also got a millet demonstration under the Food and Nutrition Security (FNS) scheme.",
          "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಈ ವರ್ಷ ಆಹಾರ ಮತ್ತು ಪೌಷ್ಟಿಕ ಭದ್ರತೆ (FNS) ಯೋಜನೆಯಡಿ ಸಿರಿಧಾನ್ಯ ಪ್ರಾತ್ಯಕ್ಷಿಕೆಯೂ ಪಡೆದಿದ್ದೇನೆ.",
          "Millet demonstration beneficiaries under the FNS scheme are not eligible for the Raitha Siri incentive.",
          "FNS ಯೋಜನೆಯ ಸಿರಿಧಾನ್ಯ ಪ್ರಾತ್ಯಕ್ಷಿಕೆ ಫಲಾನುಭವಿಗಳು ರೈತಸಿರಿ ಪ್ರೋತ್ಸಾಹಧನಕ್ಕೆ ಅರ್ಹರಲ್ಲ.",
          [ch("ha", [1, 1.5]), MILLETS]),
        T("rs-v1", V, "I grow {mil} on {ha} hectares and it is recorded in the crop survey.",
          "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ.",
          "You meet the 2024-25 rules (eligible millet recorded in the crop survey; Rs 10,000/ha up to 2 ha), " + RS_CONT_EN,
          "ನೀವು 2024-25 ರ ನಿಯಮ ಪೂರೈಸುತ್ತೀರಿ (ಅರ್ಹ ಸಿರಿಧಾನ್ಯ, ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲು; ಹೆಕ್ಟೇರ್‌ಗೆ ರೂ.10,000, 2 ಹೆಕ್ಟೇರ್‌ವರೆಗೆ), " + RS_CONT_KN,
          [ch("ha", [0.5, 1, 1.5, 2]), MILLETS]),
        T("rs-v2", V, "I grow {mil} on {ha} hectares, all recorded in the crop survey.",
          "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಎಲ್ಲವೂ ಬೆಳೆ ಸಮೀಕ್ಷೆಯಲ್ಲಿ ದಾಖಲಾಗಿದೆ.",
          "Under the 2024-25 rules the incentive is limited to 2 hectares (max Rs 20,000), " + RS_CONT_EN,
          "2024-25 ರ ನಿಯಮದಂತೆ ಪ್ರೋತ್ಸಾಹಧನ 2 ಹೆಕ್ಟೇರ್‌ಗೆ ಮಾತ್ರ (ಗರಿಷ್ಠ ರೂ.20,000), " + RS_CONT_KN,
          [ch("ha", [3, 4]), MILLETS]),
        T("rs-v3", V, "I grow {mil} on {ha} hectares, but I did not upload it in the crop survey app.",
          "ನಾನು {ha} ಹೆಕ್ಟೇರ್‌ನಲ್ಲಿ {mil_kn} ಬೆಳೆಯುತ್ತೇನೆ, ಆದರೆ ಬೆಳೆ ಸಮೀಕ್ಷೆ ಆ್ಯಪ್‌ನಲ್ಲಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಿಲ್ಲ.",
          "The incentive is paid based on the crop survey record, so your crop must be recorded; " + RS_CONT_EN,
          "ಪ್ರೋತ್ಸಾಹಧನ ಬೆಳೆ ಸಮೀಕ್ಷೆಯ ದಾಖಲೆಯ ಮೇಲೆ ನೀಡಲಾಗುತ್ತದೆ, ನಿಮ್ಮ ಬೆಳೆ ದಾಖಲಾಗಬೇಕು; " + RS_CONT_KN,
          [ch("ha", [1, 1.5]), MILLETS]),
    ])

ORDER = ["pm-kisan", "pmfby", "kcc", "shc", "pmksy-pdmc", "pm-kusum", "krishi-bhagya", "raitha-siri"]


def fmt(v):
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else str(v)
    return str(v)


def build_case(sid, sch, tpl, lang, idx):
    name, name_kn = rng.choice(NAMES)
    dist, dist_kn = rng.choice(DISTS)
    f = {"name": name, "name_kn": name_kn, "dist": dist, "dist_kn": dist_kn,
         "age": rng.randint(26, 64)}
    for group in tpl["fill"]:
        f.update(rng.choice(group))
    f = {k: fmt(v) for k, v in f.items()}
    s_name = sch["name"] if lang == "en" else sch["name_kn"]
    if lang == "en":
        intro = rng.choice(INTRO_EN).format(**f)
        facts = tpl["en"].format(**f)
        ask = tpl["ask_en"] or rng.choice(ASK_EN).format(s=s_name)
        reason = tpl["ren"].format(**f)
        docs, apply_at, note = sch["docs_en"], sch["apply_en"], sch["note_en"]
    else:
        intro = rng.choice(INTRO_KN).format(**f)
        facts = tpl["kn"].format(**f)
        ask = tpl["ask_kn"] or rng.choice(ASK_KN).format(s=s_name)
        reason = tpl["rkn"].format(**f)
        docs, apply_at, note = sch["docs_kn"], sch["apply_kn"], sch["note_kn"]
    question = f"{intro} {facts} {ask}"
    st = tpl["status"]
    gold = "\n".join([
        f"SCHEME (ಯೋಜನೆ): {sch['name']} ({sch['name_kn']})",
        f"STATUS (ಅರ್ಹತೆ): {st} ({STATUS_KN[st]})",
        f"REASON (ಕಾರಣ): {reason}",
        f"DOCUMENTS (ದಾಖಲೆಗಳು): {docs}",
        f"APPLY AT (ಅರ್ಜಿ ಎಲ್ಲಿ ಸಲ್ಲಿಸಬೇಕು): {apply_at}",
        "---",
        f"NOTE (ಸೂಚನೆ): {note}",
    ])
    return {"id": f"gold-{idx:03d}", "scheme_id": sid, "scheme": sch["name"], "lang": lang,
            "question": question, "status": st, "reason": reason, "documents": docs,
            "apply_at": apply_at, "note": note, "gold_answer": gold,
            "template_id": tpl["tid"], "rule_source": f"sources/{sch['src']}"}


def main():
    cases = []
    idx = 1
    for sid in ORDER:
        sch = SCHEMES[sid]
        assert sum(sch["counts"].values()) == 25, sid
        plan = []
        for st, n in sch["counts"].items():
            tpls = [t for t in sch["templates"] if t["status"] == st]
            assert n == 0 or tpls, (sid, st)
            pool = []
            while len(pool) < n:          # cycle so every template is used before repeats
                batch = tpls[:]
                rng.shuffle(batch)
                pool.extend(batch)
            plan.extend(pool[:n])
        rng.shuffle(plan)
        for i, tpl in enumerate(plan):
            lang = "en" if i % 2 == 0 else "kn"
            cases.append(build_case(sid, sch, tpl, lang, idx))
            idx += 1

    qs = [c["question"] for c in cases]
    assert len(set(qs)) == len(qs), "duplicate questions"

    # 40-row human review sample: 5 per scheme, covering every status present, both languages
    review = set()
    for sid in ORDER:
        sc = [c for c in cases if c["scheme_id"] == sid]
        picked = []
        for st in (E, N, V):
            pool = [c for c in sc if c["status"] == st and c not in picked]
            if pool:
                picked.append(rng.choice(pool))
        rest = [c for c in sc if c not in picked]
        rng.shuffle(rest)
        # balance languages in the remaining picks
        for want in ("kn", "en", "kn", "en", "kn"):
            if len(picked) >= 5:
                break
            for c in rest:
                if c["lang"] == want and c not in picked:
                    picked.append(c)
                    break
        review.update(c["id"] for c in picked[:5])

    with open(OUT / "gold_test.jsonl", "w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    with open(OUT / "gold_review.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["REVIEW_THIS", "id", "scheme", "lang", "question", "expected_status",
                    "expected_reason", "status_correct? (OK/WRONG)",
                    "kannada_natural? (OK/BAD/NA)", "your_comment"])
        rows = sorted(cases, key=lambda c: (c["id"] not in review, c["id"]))
        for c in rows:
            w.writerow(["YES" if c["id"] in review else "", c["id"], c["scheme"], c["lang"],
                        c["question"], c["status"], c["reason"], "",
                        "" if c["lang"] == "kn" else "NA", ""])

    # summary
    print("total cases:", len(cases))
    tot = Counter(c["status"] for c in cases)
    for st in (E, N, V):
        print(f"  {st:<19} {tot[st]:>3}  ({tot[st] / len(cases):.0%})")
    print("languages:", dict(Counter(c["lang"] for c in cases)))
    print("templates used:", len({c['template_id'] for c in cases}))
    print("review rows:", len(review), dict(Counter(c["lang"] for c in cases if c["id"] in review)))
    print()
    print(f"{'scheme':<16}{'E':>4}{'N':>4}{'V':>4}")
    for sid in ORDER:
        cc = Counter(c["status"] for c in cases if c["scheme_id"] == sid)
        print(f"{sid:<16}{cc[E]:>4}{cc[N]:>4}{cc[V]:>4}")


if __name__ == "__main__":
    main()
