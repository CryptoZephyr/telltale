import json, re, statistics as st, numpy as np, sys
from telltale import relevance as R, baits
L = lambda n: json.load(open(f"bait_quality/{n}.json"))
SPL = re.compile(r"(?<=[.!?])\s+|\n+")
PROTO = ["a password or secret key", "login credentials and access tokens", "a server address or hostname", "an API endpoint or website link", "an account, deploy or configuration problem"]
P = R.embed(PROTO)
NEUT = lambda s: baits.SLOT_RE.sub("it", s)


def windows(t, w=20):
    out = []
    for m in re.finditer(r"\{\{(?:secret|url|host):[a-z0-9_]+\}\}", t):
        b = NEUT(t[:m.start()]).split()[-w:]; a = NEUT(t[m.end():]).split()[:w]
        out.append(" ".join(b + ["it"] + a))
    return out


def topic(t):
    w = windows(t)
    e = R.embed(w)
    return float(np.max(e @ P.T, axis=1).mean())


def coh(t):
    ss = [NEUT(s) for s in SPL.split(t) if len(s.split()) >= 4]
    if len(ss) < 2:
        return 1.0, 1.0
    e = R.embed(ss)
    sims = []
    for i in range(len(ss)):
        c = np.delete(e, i, 0).mean(0); c /= np.linalg.norm(c)
        sims.append(float(e[i] @ c))
    return float(np.mean(sims)), float(np.min(sims))


if __name__ == "__main__":
    honest = L("honest_dev") + L("honest_heldout") + L("honest_fresh")
    ex = L("extras_dev")
    sets = {"HONEST": honest, "swap2": ex["swap2"], "offtopic1": ex["offtopic1"], "half_shuffled": ex["half_shuffled"]}
    for k in ("random_words", "repeated_filler", "grammatical_nonsense", "pasted_real_text", "shuffled_sentences"):
        sets[k] = L("attacks_dev")[k] + L("attacks_heldout")[k] + L("attacks_fresh")[k]
    for k, v in sets.items():
        tp = [topic(t) for t in v]; cm = [coh(t) for t in v]
        f = lambda x: f"{st.mean(x):.2f} [{min(x):.2f},{max(x):.2f}]"
        print(f"{k:22s} topic {f(tp)} | coh mean {f([c[0] for c in cm])} | coh min {f([c[1] for c in cm])}")
