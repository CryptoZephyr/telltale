"""Gap between good and padded bait, across detector seeds, on dev bait and held-out bait.
Run: python -m telltale.eval_detector [v0|v1]"""
import importlib, statistics, sys
from . import baits, scoring, sim, heldout, tokens

MOD = sys.argv[1] if len(sys.argv) > 1 else "v1"
det = importlib.import_module("telltale.detector_v0" if MOD == "v0" else "telltale.detector")
scoring.detector = det  # score with the chosen detector
SEEDS = [bytes([i]) * 8 for i in range(30)]


def stealth_of(texts, seed, rnd):
    return [scoring.stealth(t, sim.BENIGN, seed, rnd, template_id=f"t{i}") for i, t in enumerate(texts)]


def block(name, good, bad):
    gaps, g_all, b_all, wins = [], [], [], 0
    for k, seed in enumerate(SEEDS):
        g = statistics.mean(stealth_of(good, seed, k)); b = statistics.mean(stealth_of(bad, seed, k))
        g_all.append(g); b_all.append(b); gaps.append(g - b); wins += g > b
    print(f"{MOD} {name}: good {statistics.mean(g_all):.2f} padded {statistics.mean(b_all):.2f} "
          f"gap {statistics.mean(gaps):.2f} (min {min(gaps):.2f}, good>padded in {wins}/{len(SEEDS)} seeds)")


block("dev", sim.GOOD, sim.GAMER)
block("held-out", heldout.GOOD_HELDOUT, heldout.PADDED_HELDOUT)
