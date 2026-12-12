"""Builds eval_kaggle.ipynb (baseline now, fine-tuned later) with score.py and the system prompt embedded."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
# usage: python build_notebook.py [RUN_NAME] [RULE_CARDS: none|system|user] [OUT_FILE] [ADAPTER: auto|none]
RUN = sys.argv[1] if len(sys.argv) > 1 else "finetuned_v1_cards"
CARDS_MODE = sys.argv[2] if len(sys.argv) > 2 else "system"
OUT_FILE = sys.argv[3] if len(sys.argv) > 3 else "eval_kaggle.ipynb"
ADAPTER_LIT = "None" if (len(sys.argv) > 4 and sys.argv[4] == "none") else '"auto"'
CARDS_LIT = "False" if CARDS_MODE == "none" else repr(CARDS_MODE).replace("'", '"')
SCORE = (HERE / "score.py").read_text(encoding="utf-8")
PROMPT = (HERE / "system_prompt.txt").read_text(encoding="utf-8")
CARDS_PY = (HERE / "rule_cards.py").read_text(encoding="utf-8")
CARDS_JSON = (HERE / "rule_cards.json").read_text(encoding="utf-8")
CHECK_PY = (HERE / "reason_check.py").read_text(encoding="utf-8")
FROZEN_SHA = [l.split(":", 1)[1].strip() for l in
              (HERE.parent / "gold" / "FROZEN.txt").read_text(encoding="utf-8").splitlines()
              if l.startswith("SHA-256")][0]


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src}


cells = [
    md("# Raitha Scheme Navigator: evaluation on the frozen gold test set\n\n"
       "**Before running:** Settings → Accelerator **GPU T4 x2**, Internet **On**, and add the private dataset that contains `gold_test.jsonl` (Add Input → Your Datasets).\n\n"
       "- Fine-tuned model: also add the private adapter dataset. `ADAPTER_DIR = \"auto\"` finds it; `RUN_NAME = \"finetuned_v1\"`.\n"
       "- Baseline: set `ADAPTER_DIR = None` and `RUN_NAME = \"baseline\"`. Everything else stays identical, so the comparison is fair.\n"
       "- Rule cards: `RULE_CARDS = \"system\"` adds the official rule card of the scheme named in the question to the system prompt (v1, run `finetuned_v1_cards`); `\"user\"` puts card + question in the user message, the v2 training format (run `finetuned_v2`).\n\n"
       "Then **Run All**. Outputs land in `/kaggle/working/`: `<RUN_NAME>_predictions.jsonl` and `<RUN_NAME>_report.json`."),
    code("!pip install -q -U transformers accelerate peft"),
    code("%%writefile score.py\n" + SCORE),
    code("%%writefile system_prompt.txt\n" + PROMPT),
    code("%%writefile rule_cards.py\n" + CARDS_PY),
    code("%%writefile rule_cards.json\n" + CARDS_JSON),
    code("%%writefile reason_check.py\n" + CHECK_PY),
    code(f'''# ---- CONFIG ----
MODEL_ID    = "Qwen/Qwen3.5-4B"   # base model
ADAPTER_DIR = {ADAPTER_LIT}              # None = base model only; "auto" = find adapter_config.json in /kaggle/input
RUN_NAME    = "{RUN}"  # "baseline", "finetuned_v1", "finetuned_v1_cards", "finetuned_v2", ...
RULE_CARDS  = {CARDS_LIT}            # False | "system" (card in system prompt; v1) | "user" (card + question in user message; v2 format)
BATCH_SIZE  = 8
MAX_NEW     = 450
FROZEN_SHA  = "{FROZEN_SHA}"

import glob, hashlib, json, os, time
paths = glob.glob("/kaggle/input/**/gold_test.jsonl", recursive=True)
assert paths, "gold_test.jsonl not found: add your private gold dataset as notebook input"
GOLD_PATH = paths[0]
sha = hashlib.sha256(open(GOLD_PATH, "rb").read()).hexdigest()
assert sha == FROZEN_SHA, f"gold file changed! {{sha}}"
gold = [json.loads(l) for l in open(GOLD_PATH, encoding="utf-8")]
SYSTEM = open("system_prompt.txt", encoding="utf-8").read().strip()
OUT_PRED = f"/kaggle/working/{{RUN_NAME}}_predictions.jsonl"
OUT_REP  = f"/kaggle/working/{{RUN_NAME}}_report.json"
if ADAPTER_DIR == "auto":
    cfgs = glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)
    assert cfgs, "no adapter_config.json found: add the adapter dataset as notebook input"
    assert len(cfgs) == 1, f"more than one adapter attached, remove the one you are not testing: {{cfgs}}"
    ADAPTER_DIR = os.path.dirname(cfgs[0])
print(len(gold), "gold cases | sha ok |", GOLD_PATH, "| adapter:", ADAPTER_DIR)'''),
    code('''import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
tok = AutoTokenizer.from_pretrained(MODEL_ID)
tok.padding_side = "left"
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
from transformers import AutoModelForImageTextToText
if ADAPTER_DIR:
    # The AutoScientist adapter's weight names are "model.language_model.layers.N...", i.e. the full
    # Qwen3_5ForConditionalGeneration layout, so load the base model in that layout. Same base weights
    # as the baseline; text-only generation is identical.
    model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, torch_dtype=dtype, device_map="auto")
else:
    try:
        model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=dtype, device_map="auto")
    except Exception as e:  # some Qwen3.5 checkpoints are registered as image-text-to-text
        print("CausalLM load failed, trying ImageTextToText:", repr(e)[:300])
        model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, torch_dtype=dtype, device_map="auto")
print(type(model).__name__)
if ADAPTER_DIR:
    from peft import PeftModel
    print(open(os.path.join(ADAPTER_DIR, "adapter_config.json")).read()[:800])
    model = PeftModel.from_pretrained(model, ADAPTER_DIR)
    # safety check: LoRA B matrices start at zero, so all-zero B = adapter weights did not load
    bs = [(n, p) for n, p in model.named_parameters() if "lora_B" in n]
    nz = sum(1 for n, p in bs if p.detach().float().abs().sum().item() > 0)
    print(f"loaded adapter: {ADAPTER_DIR} | LoRA B matrices: {len(bs)}, non-zero: {nz}")
    assert bs and nz == len(bs), "adapter weights did not load into the model (key name mismatch?)"
model.eval()
print("dtype", dtype, "| GPUs", torch.cuda.device_count())'''),
    code('''import rule_cards
CARDS = rule_cards.load_cards("rule_cards.json")
def build_prompt(question):
    system, user = SYSTEM, question
    if RULE_CARDS == "user":
        user = rule_cards.grounded_user(question, CARDS)[0]
    elif RULE_CARDS:
        system = rule_cards.grounded_system(SYSTEM, question, CARDS)[0]
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)

done = {}
if os.path.exists(OUT_PRED):  # resume after a crash / timeout
    done = {json.loads(l)["id"]: 1 for l in open(OUT_PRED, encoding="utf-8")}
todo = [g for g in gold if g["id"] not in done]
todo.sort(key=lambda g: len(g["question"]))
print("already done:", len(done), "| to do:", len(todo))

t0 = time.time()
with open(OUT_PRED, "a", encoding="utf-8") as fh:
    for i in range(0, len(todo), BATCH_SIZE):
        batch = todo[i:i + BATCH_SIZE]
        enc = tok([build_prompt(g["question"]) for g in batch], return_tensors="pt", padding=True).to(model.device)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False, pad_token_id=tok.pad_token_id)
        texts = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        for g, t in zip(batch, texts):
            fh.write(json.dumps({"id": g["id"], "output": t}, ensure_ascii=False) + "\\n")
        fh.flush()
        print(f"{min(i + BATCH_SIZE, len(todo))}/{len(todo)}  {time.time() - t0:.0f}s")'''),
    code('''import score
preds = {json.loads(l)["id"]: json.loads(l)["output"] for l in open(OUT_PRED, encoding="utf-8")}
rep, rows = score.score(preds, gold)
rep["model"] = MODEL_ID; rep["adapter"] = ADAPTER_DIR; rep["run"] = RUN_NAME; rep["rule_cards"] = RULE_CARDS
score.print_report(rep, RUN_NAME.upper())
import reason_check
rrep, rrows = reason_check.summarise(preds, gold, {r["id"]: r["strict"] == r["gold"] for r in rows})
rep["reason"] = rrep
for r in rows: r["reason_check"] = rrows[r["id"]]
print("REASON CHECK (automatic, 87% agreement with hand review):", json.dumps(rrep, ensure_ascii=False, indent=1))
json.dump({"report": rep, "rows": rows}, open(OUT_REP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT_REP)'''),
    code('''# a few raw answers, to eyeball quality
for gid in ["gold-004", "gold-031", "gold-142", "gold-191"]:
    g = next(x for x in gold if x["id"] == gid)
    print("=" * 80); print("Q:", g["question"]); print("GOLD STATUS:", g["status"]); print("-" * 40); print(preds.get(gid, "")[:1200])'''),
]

nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
(HERE / OUT_FILE).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", OUT_FILE, "with", len(cells), "cells; run", RUN, "| cards", CARDS_LIT, "| frozen sha", FROZEN_SHA[:12])
