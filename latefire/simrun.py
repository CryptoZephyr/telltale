"""28 day simulation of the late-fire bonus with simulated providers. Every provider behaviour here is our own assumption."""
import json, random, statistics as st
from telltale import latefire as lf, scoring, sim, baits
from bait_quality import build_attacks as B

PROVIDERS = {"honest": None, "scraper": 14, "reseller": 3}   # days from arming to first use of a token
VALIDATORS = ["v1", "v2", "v3"]
SEEDS = {v: (v * 8).encode() for v in VALIDATORS}
Q_TOKEN = 0.8   # chance each validator's copy of a leaked bait actually fires


def good_pool():
    L = lambda n: json.load(open(f"bait_quality/{n}.json"))
    from bait_quality.rule_honest import RULE_HONEST
    p = L("honest_dev") + L("honest_heldout") + L("honest_fresh") + L("honest_fresh2") + RULE_HONEST
    return [t for t in p if baits.validity(t) > 0]


def run(days=28, p=0.5, d=0.0, attacker=None, store=None, seed=1, collude=None, stop_at=None):
    """attacker: None or 'shuffled'. d: provider discrimination, shuffled bait fires with p*(1-d).
    Returns list of per-day dicts {weights, scores, bonus}."""
    rnd = random.Random(seed)
    store = store or lf.Store()
    for v in VALIDATORS:
        store.set_seed(v, SEEDS[v])
    gp = good_pool()
    rnd.shuffle(gp)
    half = len(gp) // 2
    good_src, shuf_src = gp[:half], gp[half:]
    shuf = B.shuffled(random.Random(seed + 7), shuf_src, days) if attacker else []
    sched = []   # (fire_day, validator, token)
    log = []
    for day in range(days):
        miners = {"good": [good_src[day % len(good_src)]],
                  "lazy": sim.LAZY}
        miners["copier"] = list(miners["good"])      # same round copy, listed BEFORE good below
        if attacker:
            miners["attacker"] = [shuf[day]]
        blocks = {hk: 100 + day * 10 + (3 if hk == "copier" else 1) for hk in miners}   # copier commits later
        for hk, bl in miners.items():
            lf.record_commit(store, day, hk, blocks[hk], bl)
        listed = ["copier"] + [k for k in miners if k != "copier"]       # adversarial list order
        order = lf.credit_order(SEEDS["v1"], day, listed, blocks)
        prior = {}
        for t, hk in store.db.execute("SELECT text, hotkey FROM baits"):
            prior.setdefault(hk, []).append(t)
        detail = {}
        sc = scoring.round_scores({k: miners[k] for k in listed}, sim.BENIGN, SEEDS["v1"], day, prior, order=order, detail=detail)
        ids = lf.register_baits(store, day, {k: miners[k] for k in order}, detail)
        for v in VALIDATORS:
            lf.arm(store, v, day, day, list(PROVIDERS))
        # providers decide per bait and provider
        for bait_id, hk, text, passed in store.db.execute("SELECT bait_id, hotkey, text, passed FROM baits WHERE round=?", (day,)).fetchall():
            if not passed:
                continue
            mult = (1 - d) if hk == "attacker" else 1.0
            for prov, delay in PROVIDERS.items():
                if delay is None or rnd.random() >= p * mult:
                    continue
                for v in VALIDATORS:
                    if rnd.random() < Q_TOKEN:
                        tok = store.db.execute("SELECT t.slot, t.kind, t.template_id FROM tokens t WHERE t.bait_id=? AND t.validator=? AND t.provider=? LIMIT 1", (bait_id, v, prov)).fetchone()
                        if tok:
                            from telltale import tokens
                            sched.append((day + delay, v, tokens.derive(SEEDS[v], day, tok[2], tok[0], tok[1], prov)))
        if collude:   # (validators, miner): they fire their own real tokens for that miner's baits, right after arming
            vs, friend = collude
            for bait_id, in store.db.execute("SELECT bait_id FROM baits WHERE round=? AND hotkey=? AND passed=1", (day, friend)).fetchall():
                for v in vs:
                    slot, kind, tpl = store.db.execute("SELECT slot, kind, template_id FROM tokens WHERE bait_id=? AND validator=? AND provider='scraper' LIMIT 1", (bait_id, v)).fetchone()
                    from telltale import tokens as _t
                    lf.record_fire(store, v, _t.derive(SEEDS[v], day, tpl, slot, kind, "scraper"), day, SEEDS)
        for fd, v, tok in [s for s in sched if s[0] == day]:
            lf.record_fire(store, v, tok, day, SEEDS)
        b = lf.bonus(store, day)
        fs = lf.final_scores(sc, b)
        w = scoring.softmax(fs)
        log.append({"day": day, "scores": sc, "bonus": b, "weights": w, "base_weights": scoring.softmax(sc)})
        if stop_at is not None and day == stop_at:
            return log, store, sched
    return log, store, sched
