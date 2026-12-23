"""Numbers for PASSMARK3. python -m latefire.eval"""
import statistics as st, sys
from latefire import simrun

SEEDS = range(6)


def avg_w(kind, **kw):
    """Mean attacker weight over the last 7 days and over seeds, with and without the bonus."""
    with_b, base = [], []
    for s in SEEDS:
        log, _, _ = simrun.run(days=28, seed=s, attacker="shuffled", **kw)
        for r in log[-7:]:
            with_b.append(r["weights"].get(kind, 0.0)); base.append(r["base_weights"].get(kind, 0.0))
    return st.mean(with_b), st.mean(base)


if __name__ == "__main__":
    print("P4 shuffled attacker weight, last 7 days of 28, mean of 6 seeds (with bonus / without bonus)")
    print("p     " + "".join(f"d={d:<14}" for d in (0, .25, .5, .75, 1.0)))
    for p in (.25, .5, 1.0):
        row = []
        for d in (0, .25, .5, .75, 1.0):
            w, b = avg_w("attacker", p=p, d=d)
            row.append(f"{w:.2f}/{b:.2f}       ")
        print(f"{p:<5} " + "".join(row))
    print("\nP1c collusion: friend is the shuffled attacker, no provider ever fires (p=0)")
    for name, c in (("none", None), ("lone v3", (("v3",), "attacker")), ("v2+v3 collude", (("v2", "v3"), "attacker"))):
        w, b = avg_w("attacker", p=0.0, d=0.0, collude=c)
        print(f"{name:16s} attacker weight {w:.2f} (no bonus {b:.2f})")
