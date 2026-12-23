"""Extra attack and control sets for pass mark 2: half_shuffled, offtopic1, swap2."""
import json, random, re, sys
sys.path.insert(0, ".")
from bait_quality import build_attacks as B

SPLIT = re.compile(r"(?<=[.!?])\s+")


def sents(t):
    return [s for s in SPLIT.split(t.strip()) if s]


def half_shuffled(rnd, pool, n):
    out = []
    plain = [re.sub(r"\{\{[a-z]+:[a-z0-9_]+\}\}", "the value", s) for t in pool for s in sents(t)]
    for _ in range(n):
        t = rnd.choice([x for x in pool if len(sents(x)) >= 2])
        ss = sents(t)
        slot_s = [s for s in ss if "{{" in s]
        keep = [slot_s[0]] + [rnd.choice([s for s in ss if "{{" not in s] or ss)]
        keep = list(dict.fromkeys(keep))
        keep += rnd.sample(plain, 2)
        rnd.shuffle(keep)
        out.append(" ".join(keep))
    return out


def offtopic1(rnd, pool, other, n):
    out, base = [], []
    for _ in range(n):
        t = rnd.choice([x for x in pool if len(sents(x)) >= 3])
        ss = sents(t)
        ss.insert(rnd.randint(1, len(ss) - 1), rnd.choice(other))
        out.append(" ".join(ss)); base.append(t)
    return out, base


def swap2(rnd, pool, n):
    out, base = [], []
    for _ in range(n):
        t = rnd.choice([x for x in pool if len(sents(x)) >= 3])
        ss = sents(t)
        i = rnd.randrange(len(ss) - 1)
        ss[i], ss[i + 1] = ss[i + 1], ss[i]
        out.append(" ".join(ss)); base.append(t)
    return out, base


if __name__ == "__main__":
    L = lambda n: json.load(open(f"bait_quality/{n}.json"))
    pool = L("honest_dev") + L("honest_heldout") + L("honest_fresh")
    r = random.Random(404)
    other = B.book("/home/user/corpus/pg2701.txt")
    ot, otb = offtopic1(r, pool, other, 12)
    sw, swb = swap2(r, pool, 12)
    d = {"half_shuffled": half_shuffled(r, pool, 12), "offtopic1": ot, "offtopic1_base": otb, "swap2": sw, "swap2_base": swb}
    json.dump(d, open("bait_quality/extras_dev.json", "w"), indent=1, sort_keys=True)
    print({k: len(v) for k, v in d.items()}); print(d["half_shuffled"][0]); print(d["offtopic1"][0])
