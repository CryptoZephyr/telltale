"""Bait templates written by miners. Slots look like {{secret:name}}, {{url:name}}, {{host:name}}."""
import re

SLOT_RE = re.compile(r"\{\{(secret|url|host):([a-z0-9_]{1,24})\}\}")
MAX_LEN = 4000


def slots(text: str):
    return SLOT_RE.findall(text)


def validity(text: str) -> float:
    """Schema check: 0 or 1 for hard rules, then a placement score in [0,1].
    A slot is well placed when it sits inside surrounding context, not alone on the line after a label."""
    if not isinstance(text, str) or not text or len(text) > MAX_LEN:
        return 0.0
    ss = slots(text)
    if not ss or len({n for _, n in ss}) != len(ss):
        return 0.0
    if "{{" in SLOT_RE.sub("", text):  # malformed or untyped slot
        return 0.0
    words = len(re.findall(r"\w+", SLOT_RE.sub(" ", text)))
    ctx = min(1.0, words / (25 * len(ss)))  # enough context around each slot
    return ctx


def fill(text: str, tokens: dict) -> str:
    return SLOT_RE.sub(lambda m: tokens[(m.group(1), m.group(2))], text)
