"""
Gate for the dataset that comes BACK from Adaption (after rephrase / regenerate).

Adaption rewrites both questions and answers. A rewritten answer could silently flip the
STATUS label, so every adapted row is matched back to its seed row and kept only if:
  - the answer is in the locked 7-line format          (eval/score.py format_ok)
  - its STATUS equals the seed row's verified STATUS   (eval/score.py status_strict)
  - it names the same scheme
  - the answer language matches the question language (eval/score.py lang_ok)
  - the question is not a near-copy of any gold test question (char-5gram Jaccard < 0.80)

Run:  python check_adapted.py adapted/<downloaded file>.csv|.jsonl|.json
      [--prompt-col NAME] [--completion-col NAME]   (only if auto-detection guesses wrong)
Out:  adapted/train_clean.csv     rows that passed (prompt, completion, scheme_id, lang, status)
      adapted/rejected.csv        rows that failed, with the reason
      adapted/adapted_report.txt  summary
"""
import argparse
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

csv.field_size_limit(10_000_000)
KN = re.compile(r"[ಀ-೿]")


def load_rows(path):
    p = Path(path)
    if p.suffix == ".csv":
        with open(p, encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    if p.suffix == ".jsonl":
        return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    if p.suffix == ".json":
        data = json.load(open(p, encoding="utf-8"))
        return data if isinstance(data, list) else data.get("data") or data.get("rows")
    sys.exit(f"Unsupported file type {p.suffix}: download as csv, jsonl or json.")


def flatten(row):
    """Turn nested values (e.g. chat lists) into text so every cell is a string."""
    out = {}
    for k, v in row.items():
        out[k] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if v is not None else ""
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--prompt-col")
    ap.add_argument("--completion-col")
    a = ap.parse_args()

    seed = [json.loads(l) for l in open(HERE / "train_seed.jsonl", encoding="utf-8")]
    by_prompt = {s["prompt"].strip(): s for s in seed}
    by_completion = {}
    for s in seed:
        by_completion.setdefault(s["completion"].strip(), []).append(s)
    gold = [json.loads(l) for l in open(HERE.parent / "gold" / "gold_test.jsonl", encoding="utf-8")]
    gold_grams = [grams(g["question"]) for g in gold]

    rows = [flatten(r) for r in load_rows(a.file)]
    if not rows:
        sys.exit("No rows found in the file.")
    cols = list(rows[0].keys())
    print("columns in file:", cols)

    # columns that hold the ORIGINAL seed text (used only to find the verified label)
    def share(col, pred):
        return sum(1 for r in rows if pred(r.get(col, ""))) / len(rows)
    orig_prompt_cols = [c for c in cols if share(c, lambda v: v.strip() in by_prompt) > 0.5]
    orig_comp_cols = [c for c in cols if share(c, lambda v: v.strip() in by_completion) > 0.5]

    # ADAPTED columns: not named like an original/source column, and changed the most from the seed
    orig_name = re.compile(r"orig|source|^raw|before", re.I)
    in_comp = lambda v: v.strip() in by_completion
    in_prompt = lambda v: v.strip() in by_prompt
    comp_cands = [c for c in cols if share(c, lambda v: "STATUS (" in v) > 0.3] or cols
    comp_col = a.completion_col or max(
        comp_cands, key=lambda c: (not orig_name.search(c), -share(c, in_comp), share(c, format_ok)))
    q_like = lambda v: len(v) > 30 and "STATUS (" not in v
    prompt_cands = [c for c in cols if c != comp_col and share(c, q_like) > 0.5] or \
                   [c for c in cols if c != comp_col]
    prompt_col = a.prompt_col or max(
        prompt_cands, key=lambda c: (not orig_name.search(c), -share(c, in_prompt), "prompt" in c.lower()))
    print(f"adapted question column : {prompt_col}")
    print(f"adapted answer column   : {comp_col}")
    print(f"original question column: {orig_prompt_cols or '-'}   original answer column: {orig_comp_cols or '-'}")

    def find_seed(r):
        for c in orig_prompt_cols + [prompt_col]:
            s = by_prompt.get(r.get(c, "").strip())
            if s:
                return s
        for c in orig_comp_cols:
            cand = by_completion.get(r.get(c, "").strip())
            if cand:
                return cand[0]          # identical answers share scheme/status/lang, so any match is fine
        return None

    kept, rejected, why = [], [], Counter()
    seen = set()
    for i, r in enumerate(rows):
        q, ans = r.get(prompt_col, "").strip(), r.get(comp_col, "").strip()
        s = find_seed(r)
        reasons = []
        if s is None:
            reasons.append("no matching seed row (cannot verify label)")
        if not format_ok(ans):
            reasons.append("format broken")
        if s is not None:
            if status_strict(ans) != s["status"]:
                reasons.append(f"STATUS changed {s['status']} -> {status_strict(ans)}")
            first = ans.splitlines()[0] if ans else ""
            if s["scheme"] not in first:
                reasons.append("scheme changed")
            qlang = "kn" if len(KN.findall(q)) > 0.3 * max(1, len(re.findall(r"\w", q))) else "en"
            if not lang_ok(ans, qlang):
                reasons.append("answer language does not match question")
        if q in seen:
            reasons.append("duplicate question")
        tg = grams(q)
        if max(len(tg & g) / len(tg | g) for g in gold_grams) >= 0.80:
            reasons.append("too similar to a gold test question")
        if reasons:
            rejected.append({"row": i, "question": q, "answer": ans, "why": "; ".join(reasons)})
            why.update(x.split(" ->")[0] for x in reasons)
        else:
            seen.add(q)
            qlang = "kn" if KN.search(q) else "en"
            kept.append({"prompt": q, "completion": ans, "scheme_id": s["scheme_id"],
                         "lang": qlang, "status": s["status"]})

    out = HERE / "adapted"
    out.mkdir(exist_ok=True)
    with open(out / "train_clean.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["prompt", "completion", "scheme_id", "lang", "status"])
        w.writeheader()
        w.writerows(kept)
    with open(out / "rejected.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["row", "why", "question", "answer"])
        w.writeheader()
        w.writerows(rejected)

    st = Counter(k["status"] for k in kept)
    lines = [f"ADAPTED DATA GATE  ({Path(a.file).name})",
             f"rows in file: {len(rows)}   kept: {len(kept)}   rejected: {len(rejected)}",
             "rejection reasons: " + (", ".join(f"{k}: {v}" for k, v in why.most_common()) or "none"),
             "kept by status: " + ", ".join(f"{k}: {v}" for k, v in st.most_common()),
             "kept by language: " + ", ".join(f"{k}: {v}" for k, v in Counter(k['lang'] for k in kept).items()),
             "kept by scheme: " + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(k['scheme_id'] for k in kept).items()))]
    (out / "adapted_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
