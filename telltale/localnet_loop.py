"""Localnet loop: 3 bait-writing miners (good, lazy, copier), 1 validator, 3 simulated providers.
Start the node: docker run -d -p 9944:9944 -p 9945:9945 ghcr.io/raofoundation/subtensor-localnet:devnet
Run: python -m telltale.localnet_loop [ws://127.0.0.1:9944]
Signed requests, scoring, real SetWeights, round commitment published on chain, fire verified in the ledger."""
import asyncio, json, os, subprocess, sys, time
from types import SimpleNamespace
import bittensor as bt
import httpx
from bittensor.keyfiles import Keypair
from . import baits, ledger, scoring, sim, tokens

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:9944"
P = os.environ.setdefault("BT_WALLET_PATH", "/tmp/telltale-wallets")
SEED = os.urandom(32)  # validator secret seed, never leaves this process
alice = Keypair.create_from_uri("//Alice")
ALICE = SimpleNamespace(coldkey=alice, coldkeypub=alice, hotkey=alice)
rows = []


def rec(name, ok, detail=""):
    rows.append((name, "works" if ok else "broken", str(detail)[:200]))
    print(rows[-1], flush=True)


def mk(name):
    w = bt.Wallet(name=name, hotkey="default", path=P)
    try:
        w.coldkeypub; w.hotkey
    except Exception:
        w.create_new_coldkey(use_password=False, overwrite=True, suppress=True)
        w.create_new_hotkey(use_password=False, overwrite=True, suppress=True)
    return w


async def ex(c, name, intent, wallet, tries=10):
    for i in range(1, tries + 1):
        try:
            r = await c.execute(intent, wallet, shielded=False, period=None)
            if r.success:
                rec(name + (f" (try {i})" if i > 1 else ""), True, r.block_hash)
                return r
            err = r.error
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        if i == tries:
            rec(name, False, err)
            return None
        await asyncio.sleep(2)


async def main():
    kinds = ["good", "lazy", "copier"]
    owner, val = mk("cn_owner"), mk("cn_validator")
    miners = {k: mk(f"cn_miner_{k}") for k in kinds}
    async with bt.Subtensor(URL) as c:
        for w in (owner, val, *miners.values()):
            await ex(c, f"fund {w.name}", bt.Transfer(dest_ss58=w.coldkeypub.ss58_address, amount_tao=5000), ALICE)
        await ex(c, "register subnet", bt.RegisterSubnet(hotkey_ss58=owner.hotkey.ss58_address), owner)
        await asyncio.sleep(2)
        netuid = max(getattr(s, "netuid", 0) for s in await c.read("subnets"))
        rec("netuid", True, netuid)
        await ex(c, "start call", bt.StartCall(netuid=netuid), owner)
        await ex(c, "commit-reveal off (localnet has no drand)", bt.SetHyperparameter(netuid=netuid, name="commit_reveal_weights_enabled", value=False), owner, tries=60)
        await asyncio.sleep(8)
        await ex(c, "register validator", bt.BurnedRegister(netuid=netuid, hotkey_ss58=val.hotkey.ss58_address), val)
        for k, w in miners.items():
            await ex(c, f"register miner {k}", bt.BurnedRegister(netuid=netuid, hotkey_ss58=w.hotkey.ss58_address), w)
        await ex(c, "stake validator", bt.AddStake(hotkey_ss58=val.hotkey.ss58_address, netuid=netuid, amount_tao=1000, slippage_protection=False), val)
        uid_of = {n.hotkey: n.uid for n in await c.read("neurons", netuid=netuid)}
        rec("metagraph has validator and 3 miners", all(w.hotkey.ss58_address in uid_of for w in (val, *miners.values())), len(uid_of))

        env_base = dict(os.environ, TRUSTED_VALIDATORS=json.dumps({val.hotkey.ss58_address: 1}))
        procs = []
        for i, (k, w) in enumerate(miners.items()):
            env = dict(env_base, MINER_COLD=w.name, MINER_KIND=k)
            procs.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "telltale.miner_app:app", "--port", str(8101 + i)],
                                          env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        await asyncio.sleep(6)
        try:
            collected = {}
            for i, (k, w) in enumerate(miners.items()):
                body = b"{}"
                h = bt.http_auth.sign(val, method="POST", path="/bait", body=body, receiver_ss58=w.hotkey.ss58_address)
                try:
                    r = httpx.post(f"http://127.0.0.1:{8101 + i}/bait", content=body, headers=h, timeout=20)
                except Exception:  # miner offline
                    r = None
                collected[k] = scoring.fetch_baits(r)
                code = r.status_code if r is not None else "offline"
                rec(f"signed request to miner {k}", code == 200, f"{code}, {len(collected[k])} baits")
            # an unsigned request must be refused
            r = httpx.post("http://127.0.0.1:8101/bait", content=b"{}", timeout=20)
            rec("unsigned request refused", r.status_code == 401, r.status_code)
        finally:
            for p in procs:
                p.terminate()

        sc = scoring.round_scores(collected, sim.BENIGN, SEED, 1, {})
        w = scoring.softmax(sc)
        rec("scores", sc["good"] > sc["lazy"] and sc["good"] > sc["copier"], {k: round(v, 3) for k, v in sc.items()})
        # arm round 1 for three simulated providers and publish the commitment root
        issued, toks = {}, []
        for prov in sim.PROVIDERS:
            for i, t in enumerate(collected["good"]):
                for kind, name in baits.slots(t):
                    tok = tokens.derive(SEED, 1, f"good:{i}", name, kind, prov)
                    issued[tokens.token_id(tok)] = (f"good:{i}", name, kind, prov, tok)
                    toks.append(tok)
        root = ledger.round_root(toks)
        payload = ledger.commitment(1, root)
        res = None
        for mech in (0, 1):
            res = await ex(c, f"commitment on chain (mechid {mech})", bt.SetChannelCommitment(netuid=netuid, mechid=mech, channel=0, data=payload, max_burn_tao="1"), val, tries=3)
            if res:
                break
        if res:
            try:
                back = await c.identity.channel_commitment(netuid=netuid, mechid=mech, channel=0, hotkey_ss58=val.hotkey.ss58_address)
                rec("commitment read back matches", payload in str(back), str(back)[:120])
            except Exception as e:
                rec("commitment read back matches", False, f"{type(e).__name__}: {e}")
        uids = [uid_of[miners[k].hotkey.ss58_address] for k in kinds]
        if sum(w.values()) == 0:
            rec("set_weights from scores", False, "no miner reached the score floor")
        else:
            await ex(c, "set_weights from scores", bt.SetWeights(netuid=netuid, uids=uids, weights=[w[k] for k in kinds]), val, tries=40)
        await asyncio.sleep(5)
        try:
            rec("weights on chain", True, await c.read("weights", netuid=netuid))
        except Exception as e:
            rec("weights on chain", False, f"{type(e).__name__}: {e}")

    scr = next(r for r in issued.values() if r[3] == "scraper")
    needle = scr[4].split("/")[2] if scr[4].startswith("http") else scr[4]
    fire = ledger.make_fire(scr[4], "dns", "203.0.113.9", 14 * 86400, f"DNS query for {needle}")
    ok, who = ledger.verify_fire(fire, SEED, 1, issued, root, ["validator-1", "validator-2"])
    rec("simulated scraper fire attributed", ok and who == "scraper", who)
    fake_tok = tokens.derive(b"rogue", 1, "good:0", "aws", "secret", "honest")
    fake = ledger.make_fire(fake_tok, "http", "198.51.100.1", 5, f"GET {fake_tok}")
    rec("fabricated fire rejected", ledger.verify_fire(fake, SEED, 1, issued, root, ["r", "r"])[0] is False)


asyncio.run(main())
print("\n| step | result | detail |\n|---|---|---|")
for r in rows:
    print("| " + " | ".join(x.replace("|", "/") for x in r) + " |")
