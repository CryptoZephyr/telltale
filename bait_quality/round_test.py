"""Attacker (4 baits of one class) against good, lazy, copier miners, 30 seeds. Usage: python -m bait_quality.round_test <set> [nogate]"""
import json, sys, statistics as st
from telltale import scoring, sim, quality
part = sys.argv[1]
if len(sys.argv) > 2 and sys.argv[2] == "nogate":
    quality.quality = lambda t: 1.0
att = json.load(open(f"bait_quality/attacks_{part}.json"))
rows = {}
for cls, texts in att.items():
    shares, top_good, wins = [], 0, 0
    for k in range(30):
        seed = bytes([k + 40]) * 8
        ms = sim.miners()
        ms["attacker"] = [texts[(4 * k + j) % len(texts)] for j in range(4)]
        sc = scoring.round_scores(ms, sim.BENIGN, seed, k, {})
        w = scoring.softmax(sc)
        shares.append(w["attacker"]); top_good += w["good"] == max(w.values()); wins += w["attacker"] == max(w.values())
    print(f"{part} {cls:22s} attacker weight mean {st.mean(shares):.3f} max {max(shares):.3f} | good on top {top_good}/30 attacker on top {wins}/30")
