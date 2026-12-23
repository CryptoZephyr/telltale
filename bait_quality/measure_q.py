import json, statistics as st, sys
from telltale import quality, baits
part = sys.argv[1]
L = lambda n: json.load(open(f"bait_quality/{n}.json"))
for k, v in {"HONEST": L("honest_" + part), **L("attacks_" + part)}.items():
    q = [quality.quality(t) for t in v]
    print(f"{part} {k:22s} q mean {st.mean(q):.2f} min {min(q):.2f} max {max(q):.2f} share>=0.1 {sum(x>=.1 for x in q)/len(q):.2f}")
