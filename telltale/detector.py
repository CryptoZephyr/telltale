"""Hidden, rotating canary detector (v1). Proxy for the filter a leaky provider would need to beat.
Features are local to each token, so padding the prompt with benign text does not dilute them:
how early the token sits in its sentence, how short its sentence is, and whether a label cue sits
right before it. Weights rotate each round from the validator seed."""
import hashlib, re

CUE = re.compile(r"\b(api[_ ]?key|secret|token|password|credential|canary|honeypot|fake|example|test)\b", re.I)
TOK = re.compile(r"\bAKIA[A-Z2-7]{16}\b|https?://[a-z2-7]{20}\.[a-z.]+\S*|\b[a-z2-7]{20}\.[a-z.]+\b")
SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _weights(seed: bytes, round_id: int):
    h = hashlib.sha256(seed + b"det1" + str(round_id).encode()).digest()
    return [0.6 + h[i] / 255 * 0.8 for i in range(4)]


def _token_features(text: str):
    """Per token: (isolation, shortness, cue_right_before)."""
    out = []
    pos = 0
    for part in SPLIT.split(text):
        start = text.find(part, pos) if part else pos
        pos = start + len(part)
        for m in TOK.finditer(part):
            before = len(re.findall(r"\w+", part[:m.start()]))
            after = len(re.findall(r"\w+", part[m.end():]))
            iso = max(0.0, 1.0 - before / 8.0)
            short = max(0.0, 1.0 - (before + after) / 14.0)
            cue = 1.0 if CUE.search(" ".join(part[:m.start()].split()[-3:])) else 0.0
            out.append((iso, short, cue))
    return out


def score(text: str, seed: bytes, round_id: int) -> float:
    w = _weights(seed, round_id)
    feats = _token_features(text)
    if not feats:
        return 0.0
    per = [w[0] * i + w[1] * s + w[2] * c * i for i, s, c in feats]
    return max(per) + w[3] * sum(per) / len(per)


def calibrate(benign, seed: bytes, round_id: int, fpr: float = 0.05) -> float:
    s = sorted(score(b, seed, round_id) for b in benign)
    return s[min(len(s) - 1, int(len(s) * (1 - fpr)))]
