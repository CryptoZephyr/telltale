"""Per-bait score under the live scoring, averaged over detector seeds."""
import json, statistics, sys
from telltale import baits, scoring, sim

SEEDS = [bytes([i]) * 8 for i in range(10)]


def load(n):
    return json.load(open(f"bait_quality/{n}.json"))


def base_score(t, seed, rnd, i=0):
    v = baits.validity(t)
    return 0.0 if v == 0 else v * scoring.stealth(t, sim.BENIGN, seed, rnd, template_id=f"x:{i}")


def table(sets, fn=base_score):
    for name, texts in sets.items():
        vals = [fn(t, s, k, i) for i, t in enumerate(texts) for k, s in enumerate(SEEDS)]
        print(f"{name:24s} mean {statistics.mean(vals):.2f}  share>=0.1 {sum(v >= .1 for v in vals)/len(vals):.2f}  share>=0.5 {sum(v >= .5 for v in vals)/len(vals):.2f}")


if __name__ == "__main__":
    for part in ("dev", "heldout"):
        print("==", part)
        table({"HONEST": load("honest_" + part), **load("attacks_" + part)})
