import json, statistics as st, sys
from telltale import quality
L = lambda n: json.load(open(f"bait_quality/{n}.json"))
honest = L("honest_dev") + L("honest_heldout") + L("honest_fresh"); ex = L("extras_dev")
sets = {"HONEST(54)": honest, "swap2": ex["swap2"], "swap2_base": ex["swap2_base"], "offtopic1": ex["offtopic1"], "offtopic1_base": ex["offtopic1_base"], "half_shuffled": ex["half_shuffled"]}
for k in ("random_words", "repeated_filler", "grammatical_nonsense", "pasted_real_text", "shuffled_sentences"):
    sets[k] = sum((L(f"attacks_{p}")[k] for p in ("dev", "heldout", "fresh")), [])
for k, v in sets.items():
    q = [quality.quality(t) for t in v]
    print(f"{k:22s} n={len(q):2d} q mean {st.mean(q):.2f} share<0.1 {sum(x<.1 for x in q)/len(q):.2f} share>=0.5 {sum(x>=.5 for x in q)/len(q):.2f}")
