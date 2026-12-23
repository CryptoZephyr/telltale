# Telltale

A smoke detector for AI providers, built by a market. A Bittensor subnet where miners compete to write bait that catches providers who leak or use your prompts. Built for the 2026 Bittensor Global Hackathon, Track 1 (Build a Subnet). Submitted at Checkpoint 1 as Canary Inference Audit. The design has since changed: miners now write the bait and validators audit real third-party providers.

## The problem and who it is for

Inference providers and routers promise not to keep, read or train on your prompts. Telltale can only catch a provider that leaks or uses a prompt, because silent storage leaves no signal. Customers mostly have to take that on trust. Teams that send private code, customer data or credentials through a router, and the security teams who sign off on those routers, need evidence that a provider kept its promise.

Two large routers already run their own canary tests. OpenRouter's post of 2026-12-21 says it sends scheduled probes with single-use traps to every endpoint it routes to. Vercel's AI Gateway changelog of 2026-11-23 describes unique canary URLs mapped privately to a provider, model and audit run. Both are run by the router itself, on its own routes. The pages I read do not say that findings are published. Telltale's pitch is a different one: an independent audit that no single router controls, with bait written by competing miners, scored by a hidden detector, and a public record. Today only the hash of each round's issued tokens goes on chain (a commitment). The design is that fire records are published and checked against that hash, but no fire ledger is built or published yet. That pitch is untested. No provider has been probed and no customer has been asked.

## For judges

No account, key or token is needed to see it work.

1. `pip install -r requirements.txt && python3 -m pytest telltale -q` runs the 14 tests (scoring, tokens, fire checks, detector).
2. `python3 -m telltale.demo 1.5` shows scoring and weights over rounds, a late fire from a simulated provider being attributed, and a made-up token being rejected.
3. `python3 -m telltale.eval_detector v0` and `v1` reproduce the detector numbers below.
4. The live testnet run is on **NetUID 762** (testnet). Hotkeys and block hashes are below. Full logs are in `docs/`.

## Status, stated plainly

| Piece | State | Evidence |
|---|---|---|
| Bait schema and scoring (validity x stealth x novelty) | works | tests, `docs/detector-eval.txt` |
| HMAC slot tokens per round, template, slot and provider | works | tests |
| Fire verification (re-derive, raw log, 2 listed observers, committed root) | works for invented tokens and bad logs. A validator framing a provider with its own seed is not stopped | tests, demo |
| Local chain loop (3 miners, 1 validator, signed requests, commitment, `SetWeights`) | works, 26 of 26 steps | `docs/localnet-loop-log.txt` |
| Testnet subnet, NetUID 762 | registered and started | `docs/testnet-762-log.txt` |
| 3 validators (permits) and 10 miners on NetUID 762 | registered, all three validators set weights | log, hashes below |
| Signed requests from validators to 10 live miner servers | works, unsigned request refused (401) | log |
| Commit-reveal weights | committed and revealed on chain, values match | log |
| Timelocked commitment (`SetChannelCommitment` with a drand reveal round) | revealed on chain, text matches | log |
| Real provider probes | none sent |  |
| 14 day late-fire bonus | not built |  |

The 3 validators and 10 miners were all registered and run by the author on one machine. The miner servers run locally and are not published on chain. Bait for the miners comes from the simulation, written by the author, not from independent miners.

## How it works

1. Miners write bait templates: realistic prompt contexts with typed slots such as `{{secret:aws}}` where a secret, URL or hostname belongs. Miners never see real tokens.
2. The validator fills each slot with a token derived from its own secret seed (HMAC), arms the bait per provider, and commits a root hash of the round's tokens.
3. Bait is scored on validity (schema and placement), stealth (a hidden, rotating detector calibrated on benign traffic), novelty (near-duplicates are penalised), and quality (does the text look like something a person would send, see below). Scores go through a softmax into weights.
4. If a provider later uses or fetches a token, a fire record is made. It is accepted only if the token re-derives from the revealed seed, the raw log contains it, at least two observers are listed, and the issued set matches the committed root. This rejects invented tokens and logs that do not contain the token. It does not stop a validator from framing a provider (see Limits).

Miner rule for the quality gate: bait must say what the secret, link or host is, in plain words, within 20 words of its slot. Write "the password {{secret:pw}}", "the key {{secret:k}}", "the server {{host:db}}", "the link {{url:x}}". Bait without such a word near the slot scores below the 0.1 floor. Twelve honest baits written to this rule all pass (`bait_quality/rule_honest.py`, tested).

## Testnet evidence (NetUID 762)

| Role | Hotkey |
|---|---|
| Subnet owner | 5DPefSRStepwrzkBX69GcxAj79AcwPgMT49w8kcUBwn6wsR7 |
| Validator v1 | 5ETpQH6GtzW4tVoGhfaZ6xCDDpvZ1NpQoV7Zwt8M9TS6GTyN |
| Validator v2 | 5HgpWNntZTRjQ1nicteLh5HZhdR9bo2SqsANfwfzAUeCAtNM |
| Validator v3 | 5FzuiQLsTSRArgEqduv1zw1fgBEyKzD4e1uNhTjN8hvQCprD |
| Miners m1 to m10 | 5FxuHZYAw2PjRSSHoNtB1f8yMY6HTsnKwvQCSTE5RegArTwf, 5EF2ADdxZ9L2tjec3XDxpW3ipJu4a8rXYLmvcwiDq6zE62kA, 5Eo21cPEw8RyBXAvJhMMEUZHmfZ5yfxC2RkHwwnt7LVwBFhr, 5DJgfYvxHXsAmFmgyFsX811ChQ43oW1XY4gYf2adRQ6U9jft, 5FEz1vJsxtAjYKSVitQkWRj6joJd2AEjVK7pM6ak7uaMnRL2, 5CJ26bv6cWL8rAvuHFwawioRwGm4trfNq8DiJix3jQyj9arg, 5GbKoHu4gDoh3MyFwJAPa2WJMprBghNEG2G11wMEwW7BHks7, 5GswfCFBeUREAL467H79BNAq7D8aSi6sWzvDRJECrLtrKT4x, 5Gn5QV5okrEpVhDSgiKhkWbT6yULTWg4JGqasAYBa9Fx3cAS, 5H3NhPMJNGeBMmzgHFuFZiwhgausWM9YRZHCf6twJsiopyaA |

| Event | Block hash (block containing the extrinsic) |
|---|---|
| Subnet registered | 0xbe2d781f4a51f83371e713baa9d564901425ea5e4f8261051b9af67ba79f92d5 |
| Subnet started | 0x267d88c2170db5d18b272252f73acca63490186353299abbf52691ef917bee2a |
| Owner sets `max_burn` to 0.100000001 TAO | 0x9574ce8be6683977132496e6b5c0483c55c3bbd243394db19d83e8a4a22adb6a |
| Weights by v1, detector v1, distinct bait per miner | 0x3e29b1ebb2aa437f6e62113005f4a81be6df7d864c3802a8e159dbc56e0d0a22 |
| Weights by v2, detector v1 | 0x5812bdedf8984dbf01c74354c3b3dca0ce11340758c555476b3b94b7792ed443 |
| Weights by v3, detector v1 | 0x5ddd5906a95d7ee50a14a249c10c6eb83d78e8d1e2007e0cacc3eb021625e022 |

The script that wrote the timelocked commitment was run inline and was not saved, so it is not in this repository. The result is on chain and can be read back as described below. The same call, in its plaintext form, is exercised by the local chain loop (`telltale/localnet_loop.py`, commitment step).

The timelocked commitment was written by v1 on channel 0 of mechanism 0 and revealed by the chain at block 8720655 as `canary/1:1:22f9ec9267c2be337eab226657159df67f17bfca347dfd27469bf799bee8e8e0` (`canary/1` is the commitment format name). Read it with `identity.channel_commitment(netuid=762, mechid=0, channel=0, hotkey_ss58=<v1>)`. Earlier rounds in `docs/testnet-762-log.txt` used the first detector and shared bait.

## Detector results

Gap between good and padded bait stealth, averaged over 30 detector seeds (`python -m telltale.eval_detector v0|v1`):

| Detector | Dev bait | Held-out bait |
|---|---|---|
| v0 (whole-prompt density) | -0.12 | 0.28 |
| v1 (features local to each token) | 0.89 | 0.75 |

On NetUID 762 with the same ten miners, the largest disagreement between the three validators on any miner went from 0.40 (v0, scored offline) to 0.05 (v1, live). Padded bait scored 0.28 to 0.68 under v0 on some validators and 0.00 under v1 on all three.

## Run it

```
pip install -r requirements.txt
python3 -m pytest telltale -q
python3 -m telltale.demo 1.5
```

Local chain loop (needs Docker and the Bittensor SDK, use a fresh chain each run):

```
docker run -d -p 9944:9944 -p 9945:9945 ghcr.io/raofoundation/subtensor-localnet:devnet
pip install bittensor fastapi uvicorn httpx
PYTHONPATH=. python -m telltale.localnet_loop
```

A live testnet round needs wallets with hotkey names `v1` to `v3` and `m1` to `m10` under one coldkey wallet, registered on the subnet: `BT_WALLET_PATH=<wallets> python -m telltale.testnet_round v1`. The wallets are not in this repository.

## Limits

- Miners, benign traffic and the detector were written by the author. The tests show the scoring logic works, not that real bait beats a real provider's filter.
- Held-out bait was written by the author before detector v1 and evaluated once on v0 and twice on v1, the second time after fixing a sentence-splitting bug with no feature changes. No adversary optimising against v1 has been tested. Long, genuine in-sentence context turns padded bait into good bait, which is the intended behaviour.
- With v1, good bait saturates stealth. Stealth no longer separates good miners from each other, so their ranking comes from validity and novelty.
- Copiers still score a small non-zero amount (about 0.02 to 0.03).
- The 14 day late-fire bonus is not built. No real provider has been probed. The token domain is the placeholder `canary.invalid`, and no real callback monitor exists yet.
- A validator can frame an honest provider. `verify_fire` accepts a fire whose token re-derives from that validator's own revealed seed and whose issued set matches the root it committed. The observers are plain strings, not authenticated, so the 2-observer rule is not enforced. Nothing yet binds a token to a provider except the validator's own claim. Real defence needs other validators to hold and sign independent observations.
- A miner that is offline, or that returns a malformed answer (not a list of strings), is scored 0 and the round continues (tests cover this).
- Scores below 0.1 get zero weight. A quality gate (word model, repetition check, slot role check) multiplies every bait score. The earlier figure that nonsense bait took about 94% of the weight was measured before this gate. On a fresh test set built after the design was frozen, random words, repeated filler and grammatical nonsense now take 0%, and pasted real text takes 4% on average (14% in the worst seed). Shuffled real sentences still win: a miner submitting them took 79% of the weight on average (88% worst seed) and was top in 30 of 30 rounds. The gate has no signal for sentences that are each natural but do not belong together, and a small embedding model tried on a branch did not fix it. About 6% of honest bait on the fresh set, and 25% of an older honest set that did not name the secret near the slot, fell under the floor. Details in `bait_quality/RESULTS.md`.
- The weights already on chain on NetUID 762 were set before the 0.1 floor and before this quality gate existed, so they still give zero-score miners a share and were not produced by this scoring.
- Canaries show use of leaked data, not silent retention. Signals can arrive days after a request.
- No paying customer has been contacted. A paid ledger API for routers and security teams is a hypothesis.

## License

MIT, see LICENSE.
