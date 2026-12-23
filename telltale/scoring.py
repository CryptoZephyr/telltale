"""Round score = validity x stealth x novelty, then softmax to weights."""
import math, re
from . import baits, detector, tokens


def _shingles(text, k=4):
    w = re.findall(r"\w+", baits.SLOT_RE.sub("SLOT", text).lower())
    return {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def novelty(text, prior_texts):
    a = _shingles(text)
    worst = 0.0
    for p in prior_texts:
        b = _shingles(p)
        worst = max(worst, len(a & b) / max(1, len(a | b)))
    return 1.0 - worst


def stealth(text, benign, seed, round_id, provider="p0", template_id="t"):
    """1.0 when the hidden detector scores the armed bait at or below its benign threshold."""
    thr = detector.calibrate(benign, seed, round_id)
    toks = {(k, n): tokens.derive(seed, round_id, template_id, n, k, provider) for k, n in baits.slots(text)}
    s = detector.score(baits.fill(text, toks), seed, round_id)
    return 1.0 if s <= thr else max(0.0, 1.0 - (s - thr) / (thr + 1.0))


def round_scores(miner_baits: dict, benign, seed, round_id, prior: dict):
    """miner_baits: {hotkey: [bait text, ...]}; prior: {hotkey: [older texts]} from all miners."""
    out = {}
    earlier = [t for ts in prior.values() for t in ts]  # bait the network already saw
    for hk, texts in miner_baits.items():
        others = list(earlier)  # plus every miner submitted before this one in this round
        per = []
        for i, t in enumerate(texts):
            v = baits.validity(t)
            if v == 0:
                per.append(0.0)
                continue
            seen = others + [x for j, x in enumerate(texts) if j < i]
            per.append(v * stealth(t, benign, seed, round_id, template_id=f"{hk}:{i}") * novelty(t, seen))
        out[hk] = sum(per) / len(per) if per else 0.0
        earlier += texts
    return out


FLOOR = 0.1  # scores below this get zero weight. Stops empty miners. Nonsense bait can still score high, see README limits


def softmax(scores: dict, temp=0.15, floor=FLOOR):
    """Softmax over miners at or above the floor. Everyone else gets 0. If nobody qualifies, all weights are 0."""
    ex = {k: math.exp(v / temp) for k, v in scores.items() if v >= floor}
    z = sum(ex.values())
    return {k: (ex[k] / z if k in ex else 0.0) for k in scores}
