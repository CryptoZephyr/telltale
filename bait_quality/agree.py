"""Do validators agree? Same baits, different thread counts, optimisation on/off, fp32 vs int8. Compares rounded embedding features and final quality."""
import json, time, resource, sys, numpy as np
from telltale import relevance as R, quality
L = lambda n: json.load(open(f"bait_quality/{n}.json"))
texts = []
for n in ("honest_dev", "honest_heldout", "honest_fresh", "honest_fresh2"): texts += L(n)
for n in ("attacks_dev", "attacks_heldout", "attacks_fresh", "attacks_fresh2"):
    for k, v in L(n).items():
        if not k.endswith("_base"): texts += v
texts = list(dict.fromkeys(texts))
print(len(texts), "baits")
configs = {"int8 t1 opt": dict(threads=1, optimize=True), "int8 t2 opt": dict(threads=2, optimize=True), "int8 t4 opt": dict(threads=4, optimize=True),
           "int8 t4 noopt": dict(threads=4, optimize=False), "int8 t1 noopt": dict(threads=1, optimize=False),
           "fp32 t1": dict(threads=1, optimize=True, model="/home/user/models/fp32.onnx")}
res = {}
for name, cfg in configs.items():
    R._S = R.session(**cfg)
    quality._P = None
    t = time.time()
    q = [quality.quality(x) for x in texts]
    res[name] = np.array(q)
    print(f"{name:14s} {1000*(time.time()-t)/len(texts):.1f} ms/bait")
base = res["int8 t1 opt"]
for name, q in res.items():
    d = np.abs(q - base)
    print(f"{name:14s} identical {np.mean(d==0):.3f}  max diff {d.max():.4f}  baits differing by >0.02: {int((d>0.02).sum())}  flip across 0.1 floor: {int(((q>=.1)!=(base>=.1)).sum())}")
print("baits within 0.02 of a ramp edge (topic or cohesion):", sum(1 for x in texts if any(abs(quality.topic(x)-e) <= .02 for e in (quality.TOPIC_LO, quality.TOPIC_HI)) or any(abs(quality.cohesion(x)-e) <= .02 for e in (quality.COH_LO, quality.COH_HI))))
print("peak RSS MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
