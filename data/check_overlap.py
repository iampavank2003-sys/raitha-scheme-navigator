"""
Leakage + quality check for the training seed.

1. Overlap vs the held-out gold test set:
   - exact duplicate questions            -> must be 0
   - character 5-gram Jaccard similarity  -> max must stay below FAIL_AT
   - longest shared run of words           -> reported
2. Every training answer must pass our own scorer (format, STATUS label, language).

Run:  python check_overlap.py      (exit code 1 on failure)
Out:  overlap_report.txt (seed) or overlap_report_<name>.txt   Usage: python check_overlap.py [train_file.jsonl]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "eval"))
from score import status_strict, format_ok, lang_ok  # noqa: E402

FAIL_AT = 0.80   # any train question this similar to a gold question = leak
WARN_AT = 0.60


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def norm(s):
    # keep Kannada vowel signs / virama (U+0C80-0CFF), otherwise words split into fragments
    return re.sub(r"\s+", " ", re.sub(r"[^\w\sಀ-೿]", " ", s.lower())).strip()


def grams(s, n=5):
    s = norm(s)
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def longest_word_run(a, b):
    a, b = norm(a).split(), norm(b).split()
    best = 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "train_seed.jsonl"
    train = load(src if src.is_absolute() else HERE / src)
    report = HERE / ("overlap_report.txt" if src.name == "train_seed.jsonl" else f"overlap_report_{src.stem}.txt")
    gold = load(HERE.parent / "gold" / "gold_test.jsonl")
    gq = [(g["id"], g["question"], grams(g["question"])) for g in gold]
    gold_set = {g["question"] for g in gold}

    for t in train:  # v2 prompts carry a rule card; compare only the farmer's question
        t["q"] = t.get("question", t["prompt"])
    exact = [t["id"] for t in train if t["q"] in gold_set]
    sims = []
    for t in train:
        tg = grams(t["q"])
        best = max(((len(tg & g) / len(tg | g), gid, q) for gid, q, g in gq), key=lambda x: x[0])
        sims.append((best[0], t["id"], t["q"], best[1], best[2]))
    sims.sort(reverse=True)
    top = sims[:10]
    runs = [(longest_word_run(p, q), tid, gid) for _, tid, p, gid, q in top]

    # answer quality via our own scorer
    bad_fmt = [t["id"] for t in train if not format_ok(t["completion"])]
    bad_st = [t["id"] for t in train if status_strict(t["completion"]) != t["status"]]
    bad_lang = [t["id"] for t in train if not lang_ok(t["completion"], t["lang"])]

    vals = [s[0] for s in sims]
    buckets = Counter("<0.3" if v < .3 else "0.3-0.45" if v < .45 else "0.45-0.6" if v < .6
                      else "0.6-0.8" if v < .8 else ">=0.8" for v in vals)
    lines = [
        f"TRAINING DATA ({src.name}) vs GOLD TEST SET - overlap report",
        f"train rows: {len(train)}   gold rows: {len(gold)}",
        f"exact duplicate questions: {len(exact)}",
        f"char-5gram Jaccard to nearest gold question: max {max(vals):.3f}, "
        f"mean {sum(vals) / len(vals):.3f}",
        "distribution: " + ", ".join(f"{k}: {buckets.get(k, 0)}" for k in
                                     ["<0.3", "0.3-0.45", "0.45-0.6", "0.6-0.8", ">=0.8"]),
        f"rows >= {WARN_AT} (warn): {sum(v >= WARN_AT for v in vals)}   "
        f"rows >= {FAIL_AT} (fail): {sum(v >= FAIL_AT for v in vals)}",
        "",
        "10 most similar pairs (similarity, longest shared word run):",
    ]
    for (s, tid, p, gid, q), (run, _, _) in zip(top, runs):
        lines += [f"  {s:.3f}  run={run:>2}  {tid} ~ {gid}", f"     TRAIN: {p}", f"     GOLD : {q}"]
    lines += ["", "ANSWER QUALITY (our scorer applied to the training answers):",
              f"  format OK      : {len(train) - len(bad_fmt)}/{len(train)}",
              f"  STATUS matches : {len(train) - len(bad_st)}/{len(train)}",
              f"  language match : {len(train) - len(bad_lang)}/{len(train)}"]
    ok = not exact and max(vals) < FAIL_AT and not bad_fmt and not bad_st and not bad_lang
    lines += ["", "RESULT: " + ("PASS" if ok else "FAIL")]
    text = "\n".join(lines)
    report.write_text(text + "\n", encoding="utf-8")
    print(text)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
