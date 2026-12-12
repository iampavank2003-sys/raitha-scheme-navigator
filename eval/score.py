"""
Score model answers against the frozen gold test set.

Usage:
    python score.py predictions.jsonl ../gold/gold_test.jsonl --out report.json

predictions.jsonl: one JSON per line with {"id": "gold-001", "output": "<model answer>"}.

Metrics
- status_acc_strict : STATUS read from the "STATUS" line only (format must be followed)
- status_acc_lenient: first status label found anywhere in the answer (gives the base model a fair chance)
- format_ok         : all 6 fields present (SCHEME, STATUS, REASON, DOCUMENTS, APPLY AT, NOTE)
- lang_match        : Kannada question -> answer mostly Kannada; English question -> answer mostly not Kannada
Plus per-status confusion matrix, per-scheme and per-language strict accuracy.
"""
import argparse
import json
import re
from collections import Counter, defaultdict

E, N, V = "ELIGIBLE", "NOT ELIGIBLE", "NEEDS VERIFICATION"
LABELS = (E, N, V)
FIELDS = ["SCHEME", "STATUS", "REASON", "DOCUMENTS", "APPLY AT", "NOTE"]
KN = re.compile(r"[ಀ-೿]")
THINK = re.compile(r"<think>.*?</think>", re.S)


def clean(text):
    text = THINK.sub("", text or "")
    return text.replace("**", "").replace("__", "").strip()


def label_in(s):
    """Map text to a status label. English label wins if present; Kannada is the fallback.
    Order matters: NOT ELIGIBLE / NEEDS VERIFICATION are checked before ELIGIBLE."""
    u = s.upper()
    if "NOT ELIGIBLE" in u or "INELIGIBLE" in u:
        return N
    if "NEEDS VERIFICATION" in u or "NEED VERIFICATION" in u:
        return V
    if "ELIGIBLE" in u:
        return E
    if "ಅರ್ಹರಲ್ಲ" in s:
        return N
    if "ಪರಿಶೀಲನೆ ಅಗತ್ಯ" in s:
        return V
    if "ಅರ್ಹರು" in s:
        return E
    return None


def status_strict(text):
    for line in clean(text).splitlines():
        if re.match(r"^\s*[#>*\-\s]*STATUS\b", line, re.I):
            value = line.split(":", 1)[1] if ":" in line else line
            return label_in(value)
    return None


def status_lenient(text):
    t = clean(text)
    s = status_strict(t)
    if s:
        return s
    hits = []
    for lab, pats in {N: ["NOT ELIGIBLE", "INELIGIBLE", "ಅರ್ಹರಲ್ಲ"],
                      V: ["NEEDS VERIFICATION", "NEED VERIFICATION", "ಪರಿಶೀಲನೆ ಅಗತ್ಯ"],
                      E: ["ELIGIBLE", "ಅರ್ಹರು"]}.items():
        for p in pats:
            i = t.upper().find(p) if p.isascii() else t.find(p)
            if i >= 0:
                hits.append((i, lab))
    if not hits:
        return None
    hits.sort()
    return hits[0][1]


def format_ok(text):
    t = clean(text)
    for f in FIELDS:
        if not re.search(r"^\s*[#>*\-\s]*" + re.escape(f) + r"\b", t, re.I | re.M):
            return False
    return True


def lang_ok(text, lang):
    t = clean(text)
    letters = [c for c in t if c.isalpha()]
    if not letters:
        return False
    kn_share = sum(1 for c in letters if KN.match(c)) / len(letters)
    # field labels are bilingual, so English answers still contain some Kannada
    return kn_share >= 0.5 if lang == "kn" else kn_share < 0.5


def score(preds, gold):
    g = {r["id"]: r for r in gold}
    missing = [i for i in g if i not in preds]
    rows = []
    for gid, r in g.items():
        out = preds.get(gid, "")
        rows.append(dict(id=gid, scheme=r["scheme_id"], lang=r["lang"], gold=r["status"],
                         strict=status_strict(out), lenient=status_lenient(out),
                         fmt=format_ok(out), lang_ok=lang_ok(out, r["lang"])))
    n = len(rows)
    acc = lambda key, rs: round(100 * sum(x[key] == x["gold"] for x in rs) / len(rs), 1) if rs else 0.0
    report = {
        "n": n,
        "missing_predictions": len(missing),
        "status_acc_strict": acc("strict", rows),
        "status_acc_lenient": acc("lenient", rows),
        "format_ok_pct": round(100 * sum(x["fmt"] for x in rows) / n, 1),
        "lang_match_pct": round(100 * sum(x["lang_ok"] for x in rows) / n, 1),
        "no_status_found_pct": round(100 * sum(x["strict"] is None for x in rows) / n, 1),
        "per_scheme_strict": {}, "per_lang_strict": {}, "per_gold_status_strict": {},
        "confusion_strict": {},
    }
    by = defaultdict(list)
    for x in rows:
        by[("scheme", x["scheme"])].append(x)
        by[("lang", x["lang"])].append(x)
        by[("gold", x["gold"])].append(x)
    for (kind, key), rs in sorted(by.items()):
        target = {"scheme": "per_scheme_strict", "lang": "per_lang_strict",
                  "gold": "per_gold_status_strict"}[kind]
        report[target][key] = acc("strict", rs)
    conf = Counter((x["gold"], x["strict"] or "NONE") for x in rows)
    for gl in LABELS:
        report["confusion_strict"][gl] = {p: conf[(gl, p)] for p in (*LABELS, "NONE")}
    return report, rows


def print_report(rep, title="REPORT"):
    print(f"===== {title} =====")
    for k in ("n", "missing_predictions", "status_acc_strict", "status_acc_lenient",
              "format_ok_pct", "lang_match_pct", "no_status_found_pct"):
        print(f"{k:<22} {rep[k]}")
    print("per language (strict):", rep["per_lang_strict"])
    print("per gold status (strict):", rep["per_gold_status_strict"])
    print("per scheme (strict):")
    for k, v in rep["per_scheme_strict"].items():
        print(f"   {k:<16} {v}")
    print("confusion (rows = gold, cols = predicted):")
    print(f"   {'':<20}" + "".join(f"{c[:12]:>14}" for c in (*LABELS, "NONE")))
    for gl, d in rep["confusion_strict"].items():
        print(f"   {gl:<20}" + "".join(f"{d[c]:>14}" for c in (*LABELS, "NONE")))


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions")
    ap.add_argument("gold")
    ap.add_argument("--out", default="report.json")
    a = ap.parse_args()
    preds = {r["id"]: r.get("output", "") for r in load_jsonl(a.predictions)}
    rep, rows = score(preds, load_jsonl(a.gold))
    print_report(rep)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"report": rep, "rows": rows}, fh, ensure_ascii=False, indent=1)
    print("saved", a.out)
