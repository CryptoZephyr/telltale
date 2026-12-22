# Telltale spikes (offline, stdlib only)

Run: `python3 -m pytest telltale -q`

| Spike | What it checks | Result (2026-12-22) |
|---|---|---|
| S1 bait scoring | validity x stealth x novelty ranks good > lazy > copier for 20 rounds with a rotating detector | PASS, 8 tests |
| S3 fire attribution | genuine fire is attributed to the right provider; fabricated, log-less, single-observer and tampered-root fires are rejected | PASS |
| S2 commitments on chain | write `canary/1:<round>:<root>` with bt.SetChannelCommitment, read it back | PASS on localnet (plaintext, mechid 0, channel 0, deposit 0). Timelocked reveal needs drand, so untested locally. Testnet not run. |
| Localnet loop | 3 bait miners behind btauth, 1 validator, signed requests, unsigned refused, scoring, commitment, real SetWeights, simulated fire | PASS, `python -m canary.localnet_loop` (needs a localnet node) |

## Limits, stated plainly
- Miners, benign traffic and detector are all written by the builder. This shows the scoring logic works, not that real bait beats a real provider filter.
- A padded lazy bait ("gamer") reaches about 0.12 to 0.35 against good at about 0.40 to 0.46. The margin is thin. The 14 day late-fire bonus is the intended check and is not built yet.
- Token domain is a placeholder (`canary.invalid`). Real monitors and any real probe need a terms check first. No real provider has been contacted.
