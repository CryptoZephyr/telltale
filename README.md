# Telltale

A Bittensor subnet design that audits AI inference providers for prompt leaks. Built for the 2026 Bittensor Global Hackathon, Track 1 (Build a Subnet).

Telltale was submitted at Checkpoint 1 as Canary Inference Audit. The design has since changed: miners now write the bait and validators audit real third-party providers.

## Status, stated plainly

Bait scoring, HMAC token derivation and fire verification are tested offline with simulated providers. The loop runs on a local Bittensor chain. Not built yet: a testnet subnet, real provider probes, the 14 day late-fire bonus.

| Piece | State |
|---|---|
| Bait schema and scoring (validity x stealth x novelty) | works offline, 8 tests |
| HMAC slot tokens per round, template, slot and provider | works offline |
| Fire verification (re-derive, raw log, 2 observers, committed root) | works offline, fabricated fires rejected |
| Commitments on chain (`SetChannelCommitment`, plaintext) | works on a local chain, read back identical |
| Miners and validator on a local chain with signed requests and real `SetWeights` | works, 26 of 26 steps, `python -m telltale.localnet_loop` |
| Testnet subnet | not built |
| Real provider probes | none sent |

## How it works

1. Miners write bait templates: realistic prompt contexts with typed slots such as `{{secret:aws}}` where a secret, URL or hostname belongs. Miners never see real tokens.
2. The validator fills each slot with a token derived from its own secret seed (HMAC), arms the bait per provider, and commits a root hash of the round's tokens.
3. Bait is scored on validity (schema and placement), stealth (a hidden, rotating detector calibrated on benign traffic), and novelty (near-duplicates are penalised). Scores go through a softmax into weights.
4. If a provider later uses or fetches a token, a fire record is made. It is accepted only if the token re-derives from the revealed seed, the raw log contains it, at least two independent observers saw it, and the issued set matches the committed root. A rogue validator cannot frame a provider.

## Run it

```
pip install -r requirements.txt
python3 -m pytest telltale -q
python3 -m telltale.demo 1.5
```

The chain loop needs a local node and the Bittensor SDK:

```
docker run -d -p 9944:9944 -p 9945:9945 ghcr.io/raofoundation/subtensor-localnet:devnet
pip install bittensor fastapi uvicorn httpx
PYTHONPATH=. python -m telltale.localnet_loop
```

Use a fresh chain for each run.

The demo is offline. The three providers are simulated: one honest, one that uses a token after 14 days, one after 3 days.

## Limits

- Miners, benign traffic and the detector in the simulation were written by the author. The tests show the scoring logic works, not that real bait beats a real provider filter.
- Detector v1 scores features local to each token (position in its sentence, sentence length, label cue right before it), so padding no longer dilutes them. Stealth gap between good and padded bait across 30 detector seeds: v0 dev -0.12, held-out 0.28. v1 dev 0.89, held-out 0.75. Held-out padded bait was written by the author before v1, and evaluated again once after fixing a sentence-splitting bug, with no feature changes. A real adversary who optimises against the detector is not tested. Writing genuinely long in-sentence context turns padded bait into good bait, which is the intended behaviour. Run `python -m telltale.eval_detector v0` and `v1`.
- The planned 14 day late-fire bonus is the intended second check and is not built.
- The token domain is the placeholder `canary.invalid`. No real monitor exists yet.
- Canaries show use of leaked data, not silent retention. Signals can arrive days after a request.
- No paying customer yet. A paid ledger API for routers and security teams is a hypothesis.

## License

MIT, see LICENSE.
