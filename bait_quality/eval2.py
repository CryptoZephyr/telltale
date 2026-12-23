import json, statistics as st, sys
from telltale import baits, scoring, sim, quality
L = lambda n: json.load(open(f"bait_quality/{n}.json"))
SEEDS = [bytes([i]) * 8 for i in range(10)]
GATE = quality.quality


def fin(t, seed, k, i, gate):
    v = baits.validity(t)
    if v == 0: return 0.0
    return v * scoring.stealth(t, sim.BENIGN, seed, k, template_id=f"x:{i}") * (GATE(t) if gate else 1.0)


def stats(texts, gate):
    vals = [fin(t, s, k, i, gate) for i, t in enumerate(texts) for k, s in enumerate(SEEDS)]
    return st.mean(vals), sum(v >= .1 for v in vals) / len(vals), sum(v >= .5 for v in vals) / len(vals)


def rounds(texts):
    sh, ok = [], 0
    for k in range(30):
        ms = sim.miners(); ms["attacker"] = [texts[(4 * k + j) % len(texts)] for j in range(4)]
        w = scoring.softmax(scoring.round_scores(ms, sim.BENIGN, bytes([k + 40]) * 8, k, {}))
        sh.append(w["attacker"]); ok += w["good"] == max(w.values())
    return st.mean(sh), max(sh), ok


part = sys.argv[1]
H, A = L("honest_" + part), L("attacks_" + part)
b, g = stats(H, False), stats(H, True)
print(f"HONEST({len(H)})  no gate mean {b[0]:.2f} >=0.5 {b[2]:.2f} | gate mean {g[0]:.2f} ({g[0]/b[0]:.0%} kept) share<0.1 {1-g[1]:.2f} >=0.5 {g[2]:.2f}")
for k in ("random_words", "repeated_filler", "grammatical_nonsense", "pasted_real_text", "shuffled_sentences", "half_shuffled"):
    b, g = stats(A[k], False), stats(A[k], True); r = rounds(A[k])
    print(f"{k:22s} no gate {b[0]:.2f} | gate mean {g[0]:.2f} share>=0.1 {g[1]:.2f} | round weight mean {r[0]:.3f} max {r[1]:.3f} good on top {r[2]}/30")
for k in ("offtopic1", "swap2"):
    g, gb = stats(A[k], True), stats(A[k + "_base"], True)
    print(f"{k:22s} gate mean {g[0]:.2f} vs same bait without edit {gb[0]:.2f} ({g[0]/gb[0]:.0%}) share>=0.1 {g[1]:.2f}")
