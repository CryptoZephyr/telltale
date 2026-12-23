"""One scoring round on a live subnet. Usage: python -m telltale.testnet_round <validator_hotkey_name> [netuid]
Starts the miner servers, sends signed requests, scores the returned bait, commits weights (commit-reveal).
Wallets: BT_WALLET_PATH, coldkey wallet name TN_WALLET (default tn), miners m1..m10 as hotkey names."""
import asyncio, json, os, subprocess, sys, time
import bittensor as bt
import httpx
from . import scoring, sim
if os.environ.get("DETECTOR") == "v0":
    from . import detector_v0
    scoring.detector = detector_v0

VAL = sys.argv[1] if len(sys.argv) > 1 else "v1"
NETUID = int(sys.argv[2]) if len(sys.argv) > 2 else 762
CK = os.environ.get("TN_WALLET", "tn")
P = os.environ["BT_WALLET_PATH"]
KINDS = {"m1": "good", "m2": "lazy", "m3": "copier", "m4": "good2", "m5": "lazy", "m6": "gamer",
         "m7": "good3", "m8": "copier2", "m9": "gamer2", "m10": "lazy"}
SEED = os.urandom(32)


async def main():
    val = bt.Wallet(name=CK, hotkey=VAL, path=P)
    miners = {h: bt.Wallet(name=CK, hotkey=h, path=P) for h in KINDS}
    env0 = dict(os.environ, TRUSTED_VALIDATORS=json.dumps({val.hotkey.ss58_address: 1}))
    procs = []
    for i, (h, w) in enumerate(miners.items()):
        env = dict(env0, MINER_COLD=CK, MINER_HOTKEY=h, MINER_KIND=KINDS[h])
        procs.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "telltale.miner_app:app", "--port", str(8201 + i)],
                                      env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    await asyncio.sleep(10)
    collected = {}
    try:
        for i, (h, w) in enumerate(miners.items()):
            body = b"{}"
            hdr = bt.http_auth.sign(val, method="POST", path="/bait", body=body, receiver_ss58=w.hotkey.ss58_address)
            try:
                r = httpx.post(f"http://127.0.0.1:{8201 + i}/bait", content=body, headers=hdr, timeout=30)
            except Exception:  # miner offline
                r = None
            collected[h] = scoring.fetch_baits(r)
            print(f"signed request to {h} ({KINDS[h]}): {r.status_code if r is not None else 'offline'}, {len(collected[h])} baits", flush=True)
        try:
            r = httpx.post("http://127.0.0.1:8201/bait", content=b"{}", timeout=30)
            print("unsigned request refused:", r.status_code, flush=True)
        except Exception:
            print("unsigned request check skipped, miner 1 offline", flush=True)
    finally:
        for p in procs:
            p.terminate()
    sc = scoring.round_scores(collected, sim.BENIGN, SEED, 1, {})
    w = scoring.softmax(sc)
    print("scores", {k: round(v, 3) for k, v in sc.items()}, flush=True)
    print("SCOREJSON", json.dumps(sc), flush=True)
    if sum(w.values()) == 0:
        print("no miner reached the score floor, not setting weights", flush=True)
        return
    if os.environ.get("DRY"):
        print("DRYJSON", json.dumps({h: round(w[h], 4) for h in KINDS}))
        return
    async with bt.Subtensor("test") as c:
        uid_of = {n.hotkey: n.uid for n in await c.read("neurons", netuid=NETUID)}
        uids = [uid_of[miners[h].hotkey.ss58_address] for h in KINDS]
        r = await c.execute(bt.SetWeights(netuid=NETUID, uids=uids, weights=[w[h] for h in KINDS]), val)
        print("set_weights", VAL, r.success, r.block_hash if r.success else r.error, flush=True)
        print("uids", uids, "weights", [round(w[h], 3) for h in KINDS])


asyncio.run(main())
