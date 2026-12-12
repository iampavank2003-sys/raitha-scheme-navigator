"""
Build the v1 training set from the seed + Adaption's Adaptive Data run.

What Adaption returned (adapted/raitha_scheme_navigator_seed.jsonl, 644 rows):
  prompt / completion                 = our original seed row (unchanged)
  enhanced_prompt                     = Adaption's rephrased question
  enhanced_completion                 = Adaption's regenerated answer
  persona_injection                   = hidden system persona Adaption used (not trained on)

Finding: the rephrased QUESTIONS keep the farmer's facts, but the regenerated ANSWERS
changed the verified STATUS in ~15% of rows (e.g. 200 kW plant marked ELIGIBLE although
PM-KUSUM Component A needs >= 500 kW). So we:
  - keep every seed row (verified question + verified answer)
  - add each rephrased question paired with the VERIFIED seed answer, if it passes:
      * same language as the original question
      * every number in the original question still appears (land size, age, km, HP ...)
      * not a near-copy of any gold test question (char-5gram Jaccard < 0.80)
      * not a duplicate
  - never train on Adaption's regenerated answers; their STATUS flips are logged as evidence.

Run:  python build_train_v1.py
Out:  train_v1.jsonl, train_v1.csv (upload this to AutoScientist), adapted/status_flips.csv,
      adapted/build_v1_report.txt
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "eval"))
from score import status_strict, format_ok, lang_ok  # noqa: E402
from check_overlap import grams  # noqa: E402

ADAPTED = HERE / "adapted" / "raitha_scheme_navigator_seed.jsonl"
KN = re.compile(r"[ಀ-೿]")
NUM = re.compile(r"\d+(?:\.\d+)?")


def qlang(text):
    kn = len(KN.findall(text))
    return "kn" if kn > 0.3 * max(1, len(re.findall(r"\w", text))) else "en"


def main():
    seed = {s["id"]: s for s in map(json.loads, open(HERE / "train_seed.jsonl", encoding="utf-8"))}
    rows = [json.loads(l) for l in open(ADAPTED, encoding="utf-8") if l.strip()]
    gold = [json.loads(l) for l in open(HERE.parent / "gold" / "gold_test.jsonl", encoding="utf-8")]
    gold_grams = [grams(g["question"]) for g in gold]

    out, flips, why = [], [], Counter()
    seen = set()
    for s in seed.values():
        out.append({**{k: s[k] for k in ("id", "scheme_id", "lang", "status", "template_id")},
                    "prompt": s["prompt"], "completion": s["completion"], "source": "seed"})
        seen.add(s["prompt"].strip())

    for r in rows:
        s = seed.get(r["id"])
        if s is None or s["prompt"].strip() != r["prompt"].strip():
            why["cannot match seed row"] += 1
            continue
        ec = r.get("enhanced_completion", "")
        new_status = status_strict(ec)
        if new_status != s["status"]:
            flips.append({"id": s["id"], "scheme_id": s["scheme_id"], "lang": s["lang"],
                          "verified_status": s["status"], "adaption_status": new_status,
                          "question": s["prompt"], "verified_answer": s["completion"],
                          "adaption_answer": ec})
        q = (r.get("enhanced_prompt") or "").strip()
        reasons = []
        if not q:
            reasons.append("empty rephrase")
        elif qlang(q) != s["lang"]:
            reasons.append("language changed")
        elif not set(NUM.findall(s["prompt"])) <= set(NUM.findall(q)):
            reasons.append("a number from the question was lost")
        elif q in seen:
            reasons.append("duplicate")
        else:
            tg = grams(q)
            if max(len(tg & g) / len(tg | g) for g in gold_grams) >= 0.80:
                reasons.append("too similar to gold")
        if reasons:
            why.update(reasons)
            continue
        seen.add(q)
        out.append({**{k: s[k] for k in ("id", "scheme_id", "lang", "status", "template_id")},
                    "id": s["id"] + "-r", "prompt": q, "completion": s["completion"],
                    "source": "adaption_rephrase"})

    # final label/format gate on everything we will train on
    for o in out:
        assert format_ok(o["completion"]), o["id"]
        assert status_strict(o["completion"]) == o["status"], o["id"]
        assert lang_ok(o["completion"], o["lang"]), o["id"]

    with open(HERE / "train_v1.jsonl", "w", encoding="utf-8") as fh:
        for o in out:
            fh.write(json.dumps(o, ensure_ascii=False) + "\n")
    with open(HERE / "train_v1.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "prompt", "completion", "scheme_id", "lang", "status",
                                           "source"], extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    with open(HERE / "adapted" / "status_flips.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flips[0]) if flips else ["id"])
        w.writeheader()
        w.writerows(flips)

    n = len(rows)
    fc = Counter((f["verified_status"], f["adaption_status"]) for f in flips)
    st = Counter(o["status"] for o in out)
    lines = [
        "BUILD TRAIN v1",
        f"seed rows: {len(seed)}   Adaption rows: {n}",
        f"Adaption regenerated answers with a CHANGED STATUS: {len(flips)} ({100*len(flips)/n:.1f}%) -> not used",
        "  " + ", ".join(f"{a} -> {b}: {c}" for (a, b), c in fc.most_common()),
        f"rephrased questions added (paired with verified answers): {sum(o['source']=='adaption_rephrase' for o in out)}",
        "rephrases rejected: " + (", ".join(f"{k}: {v}" for k, v in why.most_common()) or "none"),
        f"TOTAL train_v1 rows: {len(out)}",
        "by status: " + ", ".join(f"{k}: {v} ({100*v/len(out):.0f}%)" for k, v in st.most_common()),
        "by language: " + ", ".join(f"{k}: {v}" for k, v in Counter(o['lang'] for o in out).most_common()),
        "by scheme: " + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(o['scheme_id'] for o in out).items())),
        "label/format/language gate on all rows: PASS",
    ]
    (HERE / "adapted" / "build_v1_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
