"""Picks the rule card(s) for a question by scheme keywords (no gold metadata), and builds the grounded system prompt."""
import json, re
from pathlib import Path

KEYS = {
    "pm-kisan": r"pm[- ]?kisan|kisan samman|ಪಿಎಂ[- ]?ಕಿಸಾನ|ಕಿಸಾನ್? ಸಮ್ಮಾನ್",
    "pmfby": r"pmfby|fasal bima|crop insurance|ಫಸಲ್? ಬಿಮಾ|ಬೆಳೆ ವಿಮೆ",
    "kcc": r"\bkcc\b|kisan credit|ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್|ಕೆಸಿಸಿ",
    "shc": r"soil health|soil test|ಮಣ್ಣು ಆರೋಗ್ಯ|ಮಣ್ಣು ಪರೀಕ್ಷೆ|ಮಣ್ಣಿನ ಆರೋಗ್ಯ|ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ",
    "pmksy-pdmc": r"pmksy|per drop|pdmc|\bdrip\b|sprinkler|micro[- ]?irrigation|ಹನಿ ನೀರಾವರಿ|ತುಂತುರು|ಸೂಕ್ಷ್ಮ ನೀರಾವರಿ",
    "pm-kusum": r"kusum|ಕುಸುಮ್|component[- ][abc]\b|ಘಟಕ-?(ಎ|ಬಿ|ಸಿ)",
    "krishi-bhagya": r"krishi bhagya|farm pond|ಕೃಷಿ ಭಾಗ್ಯ|ಕೃಷಿ ಹೊಂಡ",
    "raitha-siri": r"raith?a ?siri|raita ?siri|ರೈತ ?ಸಿರಿ|millet incentive|ಸಿರಿಧಾನ್ಯ ಪ್ರೋತ್ಸಾಹ",
}
HEADER = "\n\nOFFICIAL RULES (use ONLY these facts in REASON; do not add numbers, fees, components or rules that are not here; if the rules do not settle it, say NEEDS VERIFICATION):\n"

def load_cards(path=None):
    path = path or Path(__file__).with_name("rule_cards.json")
    return {k: v for k, v in json.load(open(path, encoding="utf-8")).items() if not k.startswith("_")}

def detect(question):
    q = question.lower()
    return [s for s, pat in KEYS.items() if re.search(pat, q)]

USER_HEADER = "OFFICIAL RULES (use ONLY these facts in REASON; do not add numbers, fees, components or rules that are not here):\n"

def grounded_user(question, cards, fallback=None):
    """v2 format: rule card(s) + question in the user message (same text in training and at answer time).
    fallback: scheme ids to use when no scheme is named (training rows pass their own scheme; the app passes None = all cards)."""
    hits = detect(question) or fallback or list(cards)
    return USER_HEADER + "\n\n".join(cards[s] for s in hits) + "\n\nFARMER'S QUESTION:\n" + question, hits

def grounded_system(system, question, cards):
    hits = detect(question) or list(cards)          # nothing named -> give all cards
    return system + HEADER + "\n\n".join(cards[s] for s in hits), hits
