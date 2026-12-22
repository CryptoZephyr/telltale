"""Fire evidence and the round commitment. A fire counts only if an independent party can re-derive the token."""
import hashlib, json
from . import tokens

PREFIX = "canary/1"


def round_root(token_list) -> str:
    leaves = sorted(tokens.token_id(t) for t in token_list)
    return hashlib.sha256("".join(leaves).encode()).hexdigest()


def commitment(round_id: int, root: str) -> str:
    return f"{PREFIX}:{round_id}:{root}"  # 8 + len + 64 hex, fits small on-chain payloads (size limit unverified)


def make_fire(token, via, source, ts, raw):
    return {"token_id": tokens.token_id(token), "via": via, "source": source, "ts": ts, "raw": raw}


def verify_fire(fire, seed, round_id, issued, committed_root, observers):
    """issued: {token_id: (template_id, slot, kind, provider, token)}.
    Accept only if: token was issued in a committed round, re-derives from the revealed seed,
    the raw log contains the token, and at least 2 independent observers saw it."""
    rec = issued.get(fire["token_id"])
    if not rec:
        return False, "unknown token"
    template_id, slot, kind, provider, token = rec
    if tokens.derive(seed, round_id, template_id, slot, kind, provider) != token:
        return False, "token does not re-derive from seed"
    if round_root([r[4] for r in issued.values()]) != committed_root:
        return False, "issued set does not match committed root"
    needle = token.split("/")[2] if token.startswith("http") else token
    if needle not in fire["raw"]:
        return False, "raw log does not contain token"
    if len(set(observers)) < 2:
        return False, "fewer than 2 independent observers"
    return True, provider
