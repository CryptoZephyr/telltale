"""HMAC slot tokens. Only the validator holds the seed, so only it can link a fire to a template, slot and provider."""
import base64, hashlib, hmac

DOMAIN = "canary.invalid"  # placeholder; the real monitor domain is set per deployment


def _mac(seed: bytes, *parts: str) -> bytes:
    return hmac.new(seed, "|".join(parts).encode(), hashlib.sha256).digest()


def derive(seed: bytes, round_id: int, template_id: str, slot: str, kind: str, provider: str) -> str:
    """Return a realistic-looking token for one slot, one provider, one round."""
    d = _mac(seed, str(round_id), template_id, slot, kind, provider)
    b32 = base64.b32encode(d).decode().rstrip("=")
    if kind == "secret":
        return "AKIA" + b32[:16]
    label = b32[:20].lower()
    if kind == "url":
        return f"https://{label}.{DOMAIN}/v1"
    if kind == "host":
        return f"{label}.{DOMAIN}"
    raise ValueError(f"unknown slot kind {kind}")


def token_id(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
