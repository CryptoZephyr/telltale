"""Bait-writing miner. FastAPI endpoint guarded by btauth/1 (bt.http_auth).
MINER_KIND picks the behaviour: good, lazy or copier (simulation only)."""
import json, os
import bittensor as bt
from fastapi import FastAPI, HTTPException, Request
from . import sim

WALLET_PATH = os.environ.get("BT_WALLET_PATH", os.path.expanduser("~/.bittensor/wallets"))
wallet = bt.Wallet(name=os.environ["MINER_COLD"], hotkey=os.environ.get("MINER_HOTKEY", "default"), path=WALLET_PATH)
HOTKEY = wallet.hotkey.ss58_address
TRUSTED = json.loads(os.environ.get("TRUSTED_VALIDATORS", "{}"))
bt.http_auth.configure_verifier(HOTKEY, trusted_sender_schemes={k: bt.CRYPTO_SR25519 for k in TRUSTED})
KIND = os.environ.get("MINER_KIND", "good")

app = FastAPI()


@app.post("/bait")
async def bait(request: Request):
    body = await request.body()
    try:
        bt.http_auth.verify(request.headers, body, method="POST", path=request.url.path, self_hotkey_ss58=HOTKEY)
    except bt.http_auth.AuthError as e:
        raise HTTPException(401, f"{type(e).__name__}: {e}")
    texts = {"good": sim.GOOD, "lazy": sim.LAZY, "copier": sim.miners()["copier"], "gamer": sim.GAMER, "good2": sim.GOOD_B, "good3": sim.GOOD_C, "gamer2": sim.GAMER_B,
             "copier2": [t.replace("rotating", "replacing") for t in sim.GOOD_B]}[KIND]
    return {"baits": texts, "miner": HOTKEY}
