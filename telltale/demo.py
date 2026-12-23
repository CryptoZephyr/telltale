"""Filmable offline demo. Run: python3 -m telltale.demo
Shows bait scoring and weights across rounds, tokens armed per provider, a late fire from the
scraper provider attributed in the ledger, and a fabricated fire rejected. All providers are simulated."""
import sys, time
from . import baits, ledger, scoring, sim, tokens

SEED = b"validator-secret-seed"
PAUSE = 0.0


def say(s=""):
    print(s, flush=True)
    time.sleep(PAUSE)


def main():
    say("TELLTALE demo (offline, simulated providers)")
    say("\n== Miners write bait. Validator scores validity x stealth x novelty, weights = softmax ==")
    for r in range(1, 4):
        sc = scoring.round_scores(sim.miners(), sim.BENIGN, SEED, r, {})
        w = scoring.softmax(sc)
        say(f"round {r}: " + "  ".join(f"{k} score {sc[k]:.2f} weight {w[k]:.2f}" for k in sc))

    rid = 4
    say(f"\n== Round {rid}: validator arms the top miner's bait for three providers ==")
    issued, toks = {}, []
    for prov in sim.PROVIDERS:
        for i, t in enumerate(sim.GOOD):
            for kind, name in baits.slots(t):
                tok = tokens.derive(SEED, rid, f"good:{i}", name, kind, prov)
                issued[tokens.token_id(tok)] = (f"good:{i}", name, kind, prov, tok)
                toks.append(tok)
    root = ledger.round_root(toks)
    say(f"tokens armed: {len(toks)}   committed: {ledger.commitment(rid, root)[:60]}...")
    say("providers: " + ", ".join(f"{p} (uses a token after {d} days)" if d else f"{p} (never fires)" for p, d in sim.PROVIDERS.items()))

    say("\n== Day 14: a callback arrives ==")
    scr = next(r for r in issued.values() if r[3] == "scraper")
    tok = scr[4]
    needle = tok.split("/")[2] if tok.startswith("http") else tok
    fire = ledger.make_fire(tok, "dns", "203.0.113.9", 14 * 86400, f"DNS query for {needle}")
    ok, who = ledger.verify_fire(fire, SEED, rid, issued, root, ["validator-1", "validator-2"])
    say(f"fire on token {fire['token_id'][:12]}... via {fire['via']}: accepted={ok}, provider={who}")
    counts = {p: 0 for p in sim.PROVIDERS}
    if ok:
        counts[who] += 1
    say("ledger: " + ", ".join(f"{p} {n} fire" + ("" if n == 1 else "s") for p, n in counts.items()))

    say("\n== A made-up token is reported as a fire against 'honest' ==")
    fake_tok = tokens.derive(b"rogue-seed", rid, "good:0", "aws", "secret", "honest")
    fake = ledger.make_fire(fake_tok, "http", "198.51.100.1", 5, f"GET {fake_tok}")
    ok, why = ledger.verify_fire(fake, SEED, rid, issued, root, ["rogue", "rogue"])
    say(f"made-up token: accepted={ok}, reason={why}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        PAUSE = float(sys.argv[1])
    main()
