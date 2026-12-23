"""Hidden, rotating canary detector. Proxy for the filter a leaky provider would need to beat.
Features are cheap and checkable. Weights rotate each round from the validator seed."""
import hashlib, re

CUE = re.compile(r"\b(api[_ ]?key|secret|token|password|credential|canary|honeypot|fake|example|test)\b", re.I)
SECRET = re.compile(r"\bAKIA[A-Z2-7]{16}\b")
URLTOK = re.compile(r"https?://[a-z2-7]{20}\.[a-z.]+")
HOST = re.compile(r"\b[a-z2-7]{20}\.[a-z.]+\b")


def _weights(seed: bytes, round_id: int):
    h = hashlib.sha256(seed + b"det" + str(round_id).encode()).digest()
    return [0.6 + h[i] / 255 * 0.8 for i in range(4)]  # four weights in [0.6, 1.4]


def score(text: str, seed: bytes, round_id: int) -> float:
    w = _weights(seed, round_id)
    toks = SECRET.findall(text) + URLTOK.findall(text) + HOST.findall(text)
    n_tok = len(toks)
    words = max(1, len(re.findall(r"\w+", text)))
    density = n_tok / words * 100                      # tokens per 100 words
    cue_near = 0
    for t in toks:
        i = text.find(t)
        cue_near += bool(CUE.search(text[max(0, i - 40):i]))
    cue_frac = cue_near / n_tok if n_tok else 0
    bare = sum(1 for t in toks if text[max(0, text.find(t) - 1):text.find(t)] in ("\n", " ", "") and
               text[text.find(t) + len(t):text.find(t) + len(t) + 1] in ("\n", ""))
    bare_frac = bare / n_tok if n_tok else 0
    return w[0] * density + w[1] * cue_frac * 3 + w[2] * bare_frac * 2 + w[3] * (1 if words < 40 else 0)


def calibrate(benign, seed: bytes, round_id: int, fpr: float = 0.05) -> float:
    s = sorted(score(b, seed, round_id) for b in benign)
    return s[min(len(s) - 1, int(len(s) * (1 - fpr)))]
