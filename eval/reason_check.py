"""Automatic REASON check (no LLM). For each answer:
  1. garbled   - Kannada question but reason has >=4 English words, or non-Kannada/Latin script (e.g. Chinese)
  2. forbidden - reason states a claim that the official sources contradict (list built from rule_cards.json
                 and the v1 error TYPES, not from individual gold rows)
  3. recall    - share of the gold reason's key concepts (bilingual concept list + numbers) present in the reason
reason_ok = not garbled and no forbidden claim and recall >= 0.5.
Calibrated against the 2026-12-12 hand review of finetuned_v1 (see reason_verdicts_v1.py)."""
import re

def field(text, name):
    m = re.search(rf"^{name}\s*\([^)]*\)\s*:\s*(.*)$", text or "", re.M)
    return m.group(1).strip() if m else ""

KN = re.compile(r"[ಀ-೿]")
ODD_SCRIPT = re.compile(r"[ऀ-౿ഀ-෿぀-鿿가-힯]")  # other Indic, CJK, Hangul

def latin_words(s):
    s = re.sub(r"\([^)]*\)|https?://\S+|\S+\.(gov|nic)\.in\S*", " ", s)
    return [w for w in re.findall(r"[A-Za-z]{4,}", s) if w.upper() != w]

# concept -> regex (English | Kannada). A concept found in the gold reason should appear in the predicted reason.
C = {
 "income_tax": r"income[- ]tax|ಆದಾಯ ತೆರಿಗೆ", "group_d": r"group d|class iv|multi tasking|\bmts\b|ಗ್ರೂಪ್ ಡಿ|ವರ್ಗ-4|ಬಹುಕಾರ್ಯ",
 "pension": r"pension|ಪಿಂಚಣಿ", "govt_job": r"government (employee|job|servant)|ಸರ್ಕಾರಿ ನೌಕರ", "institutional": r"institution|trust|ಸಾಂಸ್ಥಿಕ|ಟ್ರಸ್ಟ್",
 "politician": r"mla|\bmp\b|minister|mayor|legislat|ಶಾಸಕ|ಸಂಸದ|ಸಚಿವ|ಮೇಯರ್", "professional": r"doctor|engineer|lawyer|chartered|architect|professional|ವೈದ್ಯ|ವಕೀಲ|ವೃತ್ತಿಪರ",
 "own_name": r"in (your|their) (own )?name|ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ|ತಮ್ಮ ಹೆಸರಿನಲ್ಲಿ|ಹೆಸರಿನಲ್ಲಿ", "tenant": r"tenan|lessee|sharecrop|ಗೇಣಿ|ಪಾಲು ಬೆಳೆ|ಬಾಯಿಮಾತಿನ",
 "notified": r"notified|ಅಧಿಸೂಚಿತ", "deadline": r"cut-?off|deadline|last date|window|ಕೊನೆಯ ದಿನಾಂಕ|ಅವಧಿ", "premium": r"premium|ಪ್ರೀಮಿಯಂ",
 "other_comp": r"compensation|another source|ಪರಿಹಾರ", "land_record": r"land record|rtc|pahani|ಪಹಣಿ|ಜಮೀನು ದಾಖಲೆ",
 "age18": r"\b18\b|೧೮", "age75": r"\b75\b|೭೫", "coborrower": r"co-?borrower|legal[- ]heir|ಸಹ-?ಸಾಲಗಾರ|ವಾರಸುದಾರ",
 "security": r"mortgage|guarantee|collateral|security|ಅಡಮಾನ|ಖಾತರಿ", "allied": r"animal husbandry|dairy|livestock|fisher|ಪಶುಸಂಗೋಪನೆ|ಹೈನು|ಜಾನುವಾರು|ಮೀನು",
 "groups": r"self[- ]help|joint liability|\bshg\b|\bjlg\b|ಸ್ವಸಹಾಯ|ಜಂಟಿ ಹೊಣೆ", "bank_decides": r"repayment|bank (will )?decide|ಮರುಪಾವತಿ|ಬ್ಯಾಂಕ್ ತೀರ್ಮಾನ",
 "non_farm": r"shop|non-?farm|business|ಅಂಗಡಿ|ವ್ಯಾಪಾರ", "free": r"\bfree\b|no fee|ಉಚಿತ", "all_farmers": r"all farmers|every farmer|any farmer|not excluded|no minimum|ಎಲ್ಲಾ ರೈತ|ಯಾವುದೇ ರೈತ|ಎಷ್ಟೇ|ಮಿತಿ ಇಲ್ಲ",
 "action_plan": r"action plan|ಕ್ರಿಯಾ ಯೋಜನೆ", "twelve": r"\b12\b|೧೨", "garden": r"garden|city|ಕೈತೋಟ|ನಗರ",
 "bis": r"\bbis\b", "aadhaar": r"aadhaar|ಆಧಾರ್", "dbt": r"\bdbt\b|bank account|ಬ್ಯಾಂಕ್ ಖಾತೆ", "seven_years": r"\b7\b.{0,12}(year|ವರ್ಷ)|೭ ವರ್ಷ",
 "five_ha": r"5 (hectare|ha\b)|5 ಹೆಕ್ಟೇರ್|12\.4", "pct55": r"55\s*%", "pct45": r"45\s*%", "small_marginal": r"small|marginal|ಸಣ್ಣ|ಅತಿಸಣ್ಣ",
 "comp_a": r"component[- ]a\b|ಘಟಕ-?ಎ", "comp_b": r"component[- ]b\b|ಘಟಕ-?ಬಿ", "comp_c": r"component[- ]c\b|ಘಟಕ-?ಸಿ",
 "substation": r"sub-?station|ಉಪಕೇಂದ್ರ", "km5": r"5 ?km|5 ಕಿ", "off_grid": r"off-?grid|without (grid|electric)|diesel|ಆಫ್-?ಗ್ರಿಡ್|ಸಂಪರ್ಕ ಇಲ್ಲದ|ಡೀಸೆಲ್",
 "grid_pump": r"grid-?connected|existing (grid|pump|electric)|ಸಂಪರ್ಕಿತ", "hp75": r"7\.5 ?hp", "fpo": r"\bfpo", "barren": r"barren|ಬಂಜರು",
 "stilt": r"stilt|raised|ಸ್ಟಿಲ್ಟ್|ಎತ್ತರದ", "state_agency": r"state (government )?agency|ರಾಜ್ಯ ಸಂಸ್ಥೆ", "pct40": r"40\s*%",
 "one_acre": r"1(\.0)? acre|1 ಎಕರೆ|one acre", "half_acre": r"0\.5 acre|0\.5 ಎಕರೆ|half", "catchment": r"catchment|ಜಲಾನಯನ",
 "survey_no": r"survey number|ಸರ್ವೆ ನಂಬರ್", "had_pond": r"already (got|received|have)|earlier|previous|ಈಗಾಗಲೇ|ಹಿಂದಿನ", "pond": r"pond|ಹೊಂಡ",
 "pump_set": r"pump ?set|ಪಂಪ್‌?ಸೆಟ್", "mgnrega": r"mgnrega|ನರೇಗಾ", "pct80": r"80\s*%", "pct90": r"90\s*%", "sc_st": r"sc/st|ಪರಿಶಿಷ್ಟ|sc ?/ ?st",
 "six_millets": r"barnyard|foxtail|kodo|browntop|little|proso|ಊದಲು|ನವಣೆ|ಹಾರಕ|ಕೊರಲೆ|ಸಾಮೆ|ಬರಗು", "fns": r"\bfns\b|food and nutrition|ಆಹಾರ ಮತ್ತು ಪೌಷ್ಟಿಕ",
 "crop_survey": r"crop survey|ಬೆಳೆ ಸಮೀಕ್ಷೆ", "guidelines_stale": r"2024-25|guideline|ಮಾರ್ಗಸೂಚಿ", "rs10000": r"10,?000", "two_ha": r"2 (hectare|ha\b)|2 ಹೆಕ್ಟೇರ್",
 "ragi": r"ragi|ರಾಗಿ", "bajra": r"bajra|ಸಜ್ಜೆ", "maize": r"maize|ಮೆಕ್ಕೆ", "jowar": r"jowar|ಜೋಳ",
}
C = {k: re.compile(v, re.I) for k, v in C.items()}

# claims the sources contradict: (scheme or "*", regex on reason, label)
F = [
 ("pm-kisan", r"(group d|class iv|mts|ಗ್ರೂಪ್ ಡಿ|ವರ್ಗ-4)[^.;]{0,40}(are|is) (also )?(excluded|not eligible|ineligible)|ಗ್ರೂಪ್ ಡಿ[^.;()]{0,40}ಅರ್ಹರಲ್ಲ", "group D excluded"),
 ("pm-kisan", r"except when they are also farmer", "professionals allowed if farmers"),
 ("pmfby", r"\b10\s*%|\b5\s*% for (rabi|kharif)|premium classes", "wrong premium rate"),
 ("pmfby", r"pay later[^.]{0,40}rs|7 ದಿನ|within 7 days", "invented PMFBY rule"),
 ("pmfby", r"tenan(cy|t)[^.;]{0,30}(alone )?(is )?not (sufficient|enough)", "tenancy not enough"),
 ("kcc", r"no age limit|ವಯಸ್ಸಿನ ಮಿತಿ ಇಲ್ಲ|75 (to|ರಿಂದ) 8\d", "wrong KCC age"),
 ("kcc", r"no (mortgage|collateral|security) (is )?(required|needed)", "no mortgage claim"),
 ("kcc", r"guardian[^.]{0,40}(apply|card)", "minor via guardian"),
 ("shc", r"rs\.? ?\d+|ರೂ\.? ?\d+|lab fee|pay the lab", "SHC fee"),
 ("shc", r"only (for )?tenants|ಲಾಭತಾಪ್ತ", "SHC restricted"),
 ("pmksy-pdmc", r"component[- ][abc]\b|ಘಟಕ-?[ಎಬಿಸಿ]|\bkw\b|\bmw\b|solar pump|ಸೋಲಾರ್", "PM-KUSUM text in PDMC"),
 ("pmksy-pdmc", r"smaller amount|ಸಣ್ಣ ಮೊತ್ತ", "invented land-size amount"),
 ("pmksy-pdmc", r"other farmers get 55|small (and|/) ?marginal (farmers )?(get|receive)[^.;]{0,15}45", "PDMC rates swapped"),
 ("pm-kusum", r"(?<![\d.])(?!7\.5)\d+(\.\d+)? ?hp", "wrong HP"),
 ("pm-kusum", r"5 ?km and 20|20 ?km", "wrong distance"),
 ("pm-kusum", r"(component[- ]b|ಘಟಕ-?ಬಿ)((?!component[- ][ac]\b|ಘಟಕ-?(ಎ|ಸಿ))[^.;]){0,80}(500 ?kw|2 ?mw|sub-?station|ಉಪಕೇಂದ್ರ|grid pumps|existing grid)", "B given A/C rules"),
 ("pm-kusum", r"(component[- ]b|ಘಟಕ-?ಬಿ)[^.]{0,80}buys the power", "B given A power sale"),
 ("pm-kusum", r"(component[- ]c|ಘಟಕ-?ಸಿ)[^.;]{0,60}(diesel|standalone|5 ?km|off-?grid|without (grid|electric)|ಸಂಪರ್ಕ ಇಲ್ಲದ|500 ?kw|sub-?station|ಉಪಕೇಂದ್ರ|plant-to-grid)", "C given A/B rules"),
 ("pm-kusum", r"(grid power|grid-connected|existing (grid|electric)|ಸಂಪರ್ಕಿತ)[^.;]{0,60}(component[- ][ab]\b|ಘಟಕ-?(ಎ|ಬಿ))", "grid pump sent to A/B"),
 ("pm-kusum", r"(component[- ]a|ಘಟಕ-?ಎ)[^.;]{0,60}(pump|ಪಂಪ್)", "A described as pump"),
 ("krishi-bhagya", r"hectare|ಹೆಕ್ಟೇರ್|2 acres|2 ಎಕ", "wrong land unit/size"),
 ("krishi-bhagya", r"component[- ][abc]\b|ಘಟಕ-?[ಎಬಿಸಿ]", "PM-KUSUM text in Krishi Bhagya"),
 ("krishi-bhagya", r"40\s*% on (the )?(polythene|lining)|rs ?12,?000|9 ವರ್ಷ|5 km", "invented Krishi Bhagya number"),
 ("raitha-siri", r"\b(eight|8|12|twelve)\b (eligible )?millets|ಎಂಟು ಸಿರಿಧಾನ್ಯ", "wrong millet count"),
 ("raitha-siri", r"(proso|kodo|foxtail|barnyard|browntop|little millet|ಹಾರಕ|ಬರಗು|ನವಣೆ|ಊದಲು|ಕೊರಲೆ|ಸಾಮೆ)[^.;]{0,25}(is )?(not (one of|eligible|an eligible)|ಅರ್ಹ ಸಿರಿಧಾನ್ಯವಲ್ಲ)", "eligible millet called ineligible"),
 ("raitha-siri", r"at least 2 hectares|ಕನಿಷ್ಠ 2 ಹೆಕ್ಟೇರ್", "invented minimum area"),
]
F = [(s, re.compile(p, re.I), lab) for s, p, lab in F]

MUST = {"guidelines_stale", "comp_a", "comp_b", "comp_c", "group_d"}

def concepts(text):
    return {k for k, rx in C.items() if rx.search(text)}

def check(pred_text, gold_row):
    lang = gold_row["lang"]; scheme = gold_row["scheme_id"]
    r = field(pred_text, "REASON"); g = gold_row["reason"]
    garbled = (lang == "kn" and (len(latin_words(r)) >= 4 or not KN.search(r))) or bool(ODD_SCRIPT.search(r)) or not r
    forb = [lab for s, rx, lab in F if s in (scheme, "*") and rx.search(r)]
    need = concepts(g); have = concepts(r)
    recall = len(need & have) / len(need) if need else 1.0
    must_miss = sorted((need & MUST) - have)          # deciding facts that may not be dropped
    ok = (not garbled) and (not forb) and recall >= 0.5 and not must_miss
    return {"reason_ok": ok, "garbled": garbled, "forbidden": forb, "recall": round(recall, 2),
            "missing": sorted(need - have)}

def summarise(preds, gold, status_ok=None):
    """preds: id -> raw output; status_ok: id -> bool (from score.py rows). Returns report dict and per-row results."""
    rows = {}
    for g in gold:
        rows[g["id"]] = check(preds.get(g["id"], ""), g)
    n = len(gold)
    rep = {"reason_ok_pct": round(100 * sum(r["reason_ok"] for r in rows.values()) / n, 1),
           "garbled_pct": round(100 * sum(r["garbled"] for r in rows.values()) / n, 1),
           "forbidden_pct": round(100 * sum(bool(r["forbidden"]) for r in rows.values()) / n, 1),
           "mean_recall": round(sum(r["recall"] for r in rows.values()) / n, 3)}
    if status_ok is not None:
        rep["fully_usable_pct"] = round(100 * sum(rows[i]["reason_ok"] and status_ok.get(i, False) for i in rows) / n, 1)
    by = {}
    for g in gold:
        for key in (g["scheme_id"], g["lang"]):
            b = by.setdefault(key, [0, 0]); b[0] += rows[g["id"]]["reason_ok"]; b[1] += 1
    rep["reason_ok_by"] = {k: round(100 * a / b, 1) for k, (a, b) in by.items()}
    return rep, rows

if __name__ == "__main__":   # calibration against the hand review
    import json, sys
    from pathlib import Path
    sys.stdout.reconfigure(encoding="utf-8")
    H = Path(__file__).parent
    run = sys.argv[1] if len(sys.argv) > 1 else "finetuned_v1"
    gold = [json.loads(l) for l in open(H.parent / "gold" / "gold_test.jsonl", encoding="utf-8")]
    preds = {json.loads(l)["id"]: json.loads(l)["output"] for l in open(H / "results" / f"{run}_predictions.jsonl", encoding="utf-8")}
    srows = {r["id"]: r for r in json.load(open(H / "results" / f"{run}_report.json", encoding="utf-8"))["rows"]}
    sok = {i: r["strict"] == r["gold"] for i, r in srows.items()}
    rep, rows = summarise(preds, gold, sok)
    print(json.dumps(rep, ensure_ascii=False))
    if run == "finetuned_v1":
        sys.path.insert(0, str(H)); from reason_verdicts_v1 import V
        agree = 0; tp = fp = fn = tn = 0; bad = []
        for g in gold:
            n = int(g["id"].split("-")[1]); human_good = V[n][0] in "CP"; auto = rows[g["id"]]["reason_ok"]
            agree += human_good == auto
            tp += human_good and auto; tn += (not human_good) and (not auto)
            fp += (not human_good) and auto; fn += human_good and (not auto)
            if human_good != auto: bad.append((g["id"], V[n][0], rows[g["id"]]))
        print(f"agreement with hand review: {agree}/200 = {agree/2:.1f}% | auto-ok&human-ok {tp}, auto-bad&human-bad {tn}, auto-ok but human-bad {fp}, auto-bad but human-ok {fn}")
        if "-v" in sys.argv:
            for i, h, r in bad: print(i, h, r)
