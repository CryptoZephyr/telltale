"""Round score = validity x stealth x novelty x quality, then softmax to weights."""
import math, re
from . import baits, detector, quality, tokens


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


def clean_answer(texts):
    """A miner's answer must be a list of strings. Anything else (None, a dict, [123]) counts as empty or as a zero-score entry."""
    if not isinstance(texts, list):
        return []
    return [t if isinstance(t, str) else "" for t in texts]


def fetch_baits(resp):
    """Bait list from an HTTP response. None (miner offline), a bad status, or a body that isn't the expected JSON, or a "baits" value that isn't a list, gives [] and non-string entries become empty strings."""
    try:
        if resp is None or resp.status_code != 200:
            return []
        return clean_answer(resp.json()["baits"])
    except Exception:
        return []


def round_scores(miner_baits: dict, benign, seed, round_id, prior: dict, order=None, detail=None):
    """miner_baits: {hotkey: [bait text, ...]}; prior: {hotkey: [older texts]} from all miners.
    order: hotkeys in credit order, earliest commit first (see latefire.credit_order). Default is the dict order, which a miner can influence, so live rounds should pass it."""
    out = {}
    if order is not None:
        miner_baits = {hk: miner_baits[hk] for hk in order if hk in miner_baits} | {hk: v for hk, v in miner_baits.items() if hk not in order}
    earlier = [t for ts in prior.values() for t in ts]  # bait the network already saw
    for hk, texts in miner_baits.items():
        texts = clean_answer(texts)
        others = list(earlier)  # plus every miner submitted before this one in this round
        per = []
        for i, t in enumerate(texts):
            v = baits.validity(t)
            if v == 0:
                per.append(0.0)
                continue
            seen = others + [x for j, x in enumerate(texts) if j < i]
            per.append(v * stealth(t, benign, seed, round_id, template_id=f"{hk}:{i}") * novelty(t, seen) * quality.quality(t))
        out[hk] = sum(per) / len(per) if per else 0.0
        if detail is not None:
            detail[hk] = per
        earlier += texts
    return out


FLOOR = 0.1  # scores below this get zero weight. Stops empty miners. Nonsense bait is handled by quality.py, see README limits


def softmax(scores: dict, temp=0.15, floor=FLOOR):
    """Softmax over miners at or above the floor. Everyone else gets 0. If nobody qualifies, all weights are 0."""
    ex = {k: math.exp(v / temp) for k, v in scores.items() if v >= floor}
    z = sum(ex.values())
    return {k: (ex[k] / z if k in ex else 0.0) for k in scores}
