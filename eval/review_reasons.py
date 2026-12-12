"""Builds a side-by-side reason review sheet for a predictions file vs the gold set, plus automatic checks."""
import csv, json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
run = sys.argv[1] if len(sys.argv) > 1 else "finetuned_v1"
gold = {json.loads(l)["id"]: json.loads(l) for l in open(HERE.parent / "gold" / "gold_test.jsonl", encoding="utf-8")}
preds = {json.loads(l)["id"]: json.loads(l)["output"] for l in open(HERE / "results" / f"{run}_predictions.jsonl", encoding="utf-8")}
rows = {r["id"]: r for r in json.load(open(HERE / "results" / f"{run}_report.json", encoding="utf-8"))["rows"]}

def field(text, name):
    m = re.search(rf"^{name}\s*\([^)]*\)\s*:\s*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""

KN = re.compile(r"[ಀ-೿]")
def latin_words(s):  # English words outside brackets / URLs / known codes
    s = re.sub(r"\([^)]*\)|https?://\S+|\S+\.(gov|nic)\.in\S*", " ", s)
    return [w for w in re.findall(r"[A-Za-z]{4,}", s) if w.upper() != w]

out = []
for gid, g in gold.items():
    p = preds[gid]; r = rows[gid]
    pr, pd, pa, pn = field(p, "REASON"), field(p, "DOCUMENTS"), field(p, "APPLY AT"), field(p, "NOTE")
    flags = []
    if r["strict"] != g["status"]: flags.append("STATUS_WRONG")
    if g["lang"] == "kn" and len(latin_words(pr)) >= 4: flags.append("KN_REASON_HAS_ENGLISH")
    if g["lang"] == "en" and KN.search(pr): flags.append("EN_REASON_HAS_KANNADA")
    if pd and pd != g["documents"]: flags.append("DOCS_DIFFER")
    if pa and pa != g["apply_at"]: flags.append("APPLY_DIFFER")
    if not pn: flags.append("NO_NOTE")
    out.append({"id": gid, "scheme": g["scheme_id"], "lang": g["lang"], "gold_status": g["status"], "pred_status": r["strict"],
                "flags": " ".join(flags), "question": g["question"], "gold_reason": g["reason"], "pred_reason": pr,
                "gold_documents": g["documents"], "pred_documents": pd, "gold_apply_at": g["apply_at"], "pred_apply_at": pa,
                "reason_verdict": "", "reviewer_note": ""})

with open(HERE / "results" / f"{run}_reason_review.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
c = Counter(f for o in out for f in o["flags"].split())
print(len(out), "rows;", dict(c))
