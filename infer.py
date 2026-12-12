"""Ask Raitha Scheme Navigator a question (English or Kannada).

The model must be given the official rule card for the scheme: rule_cards.py picks it from the
question text and puts it in the prompt, exactly as in training and in the published evaluation.

  pip install "transformers>=5" peft accelerate torch
  python infer.py --adapter PATH_OR_HF_REPO "I have 2 acres and pay income tax. Am I eligible for PM-KISAN?"
  python infer.py --adapter PATH_OR_HF_REPO --cards system "..."   # v1 adapter: card goes in the system prompt

Needs a GPU with about 10 GB (bf16). Output is the 7-line answer:
SCHEME / STATUS / REASON / DOCUMENTS / APPLY AT / --- / NOTE.
"""
import argparse
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModelForImageTextToText
from peft import PeftModel

import sys
HERE = Path(__file__).resolve().parent
EVAL = HERE / "eval" if (HERE / "eval" / "rule_cards.py").exists() else HERE
sys.path.insert(0, str(EVAL))
import rule_cards  # noqa: E402
BASE = "Qwen/Qwen3.5-4B"


def load(adapter):
    dtype = torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported() else torch.float16
    tok = AutoTokenizer.from_pretrained(BASE)
    # The adapter's weight names follow the full Qwen3.5 (image-text-to-text) layout; text-only use is unaffected.
    model = AutoModelForImageTextToText.from_pretrained(BASE, dtype=dtype, device_map="auto")
    model = PeftModel.from_pretrained(model, adapter).eval()
    return tok, model


def build_prompt(tok, question, cards, mode):
    system = (EVAL / "system_prompt.txt").read_text(encoding="utf-8").strip()
    user = question
    if mode == "user":
        user, hits = rule_cards.grounded_user(question, cards)
    else:
        system, hits = rule_cards.grounded_system(system, question, cards)
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return text, hits


def answer(tok, model, question, cards, mode="user", max_new_tokens=320):
    text, hits = build_prompt(tok, question, cards, mode)
    enc = tok(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip(), hits


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--adapter", required=True, help="local folder or Hugging Face repo id of the LoRA adapter")
    ap.add_argument("--cards", choices=["user", "system"], default="system",
                    help="where the rule card goes: 'system' for the released v1 adapter (default), 'user' for v2-style prompts")
    a = ap.parse_args()
    cards = rule_cards.load_cards(EVAL / "rule_cards.json")
    tok, model = load(a.adapter)
    reply, hits = answer(tok, model, a.question, cards, a.cards)
    print(f"[rule cards used: {', '.join(hits)}]\n")
    print(reply)
