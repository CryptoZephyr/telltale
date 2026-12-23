"""Late-fire bonus. Pays miners when their bait later makes a provider use a token.
State lives in SQLite so it survives a validator restart. See latefire/PASSMARK3.md for the design.
Everything here is tested against simulated providers only."""
import hashlib, hmac, json, os, re, sqlite3
from . import baits, scoring, tokens

WINDOW = 14          # days a fire may follow issue, and days a confirmed fire counts
QUORUM = 2           # distinct validators whose tokens for the same bait and provider must fire
BETA = 0.5           # score added at full bonus
FULL_AT = 2          # confirmed (bait group, provider) pairs for a full bonus
DUP = 0.6            # 4-gram Jaccard at or above this makes a bait a copy
FLOOR = scoring.FLOOR

SCHEMA = """
CREATE TABLE IF NOT EXISTS seeds(validator TEXT PRIMARY KEY, seed TEXT);
CREATE TABLE IF NOT EXISTS commits(round INT, hotkey TEXT, block INT, hash TEXT, PRIMARY KEY(round, hotkey));
CREATE TABLE IF NOT EXISTS baits(bait_id TEXT PRIMARY KEY, round INT, hotkey TEXT, idx INT, text TEXT, group_id TEXT, owner TEXT, passed INT);
CREATE TABLE IF NOT EXISTS tokens(token_id TEXT, validator TEXT, round INT, day INT, bait_id TEXT, group_id TEXT, provider TEXT, slot TEXT, kind TEXT, template_id TEXT, PRIMARY KEY(token_id, validator));
CREATE TABLE IF NOT EXISTS fires(token_id TEXT, validator TEXT, day INT, PRIMARY KEY(token_id, validator));
"""


class Store:
    def __init__(self, path=":memory:"):
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        if path != ":memory:":
            os.chmod(path, 0o600)

    def close(self):
        self.db.commit(); self.db.close()

    def set_seed(self, validator, seed: bytes):
        self.db.execute("INSERT OR REPLACE INTO seeds VALUES (?,?)", (validator, seed.hex())); self.db.commit()

    def seed(self, validator):
        r = self.db.execute("SELECT seed FROM seeds WHERE validator=?", (validator,)).fetchone()
        return bytes.fromhex(r[0]) if r else None


# ---- ordering and credit ----
def commit_hash(bait_list) -> str:
    return hashlib.sha256(json.dumps(bait_list, sort_keys=True).encode()).hexdigest()


def credit_order(seed: bytes, round_id: int, hotkeys, commit_blocks: dict):
    """Earliest commit block first. Ties are broken by an HMAC lottery the miners cannot predict, never by list position."""
    tie = lambda hk: hmac.new(seed, f"order|{round_id}|{hk}".encode(), hashlib.sha256).hexdigest()
    return sorted(hotkeys, key=lambda hk: (commit_blocks.get(hk, 10 ** 12), tie(hk)))


def verify_reveal(store, round_id, hotkey, bait_list) -> bool:
    r = store.db.execute("SELECT hash FROM commits WHERE round=? AND hotkey=?", (round_id, hotkey)).fetchone()
    return bool(r) and r[0] == commit_hash(bait_list)


def record_commit(store, round_id, hotkey, block, bait_list):
    store.db.execute("INSERT OR IGNORE INTO commits VALUES (?,?,?,?)", (round_id, hotkey, block, commit_hash(bait_list))); store.db.commit()


def register_baits(store, round_id, ordered: dict, scores: dict):
    """ordered: {hotkey: [texts]} in credit order. scores: {hotkey: per-bait score list}. Returns {(hotkey, idx): bait_id}."""
    reg = store.db.execute("SELECT bait_id, text, group_id, owner FROM baits").fetchall()
    cache = [(g, o, scoring._shingles(t)) for _, t, g, o in reg]
    ids = {}
    for hk, texts in ordered.items():
        for i, t in enumerate(texts):
            sh = scoring._shingles(t) if isinstance(t, str) else set()
            group, owner = None, hk
            for g, o, other in cache:
                if sh and len(sh & other) / max(1, len(sh | other)) >= DUP:
                    group, owner = g, o
                    break
            bait_id = hashlib.sha256(f"{round_id}|{hk}|{i}|{t}".encode()).hexdigest()[:24]
            group = group or bait_id
            passed = int(scores.get(hk, [0] * (i + 1))[i] >= FLOOR) if isinstance(scores.get(hk), list) else 0
            store.db.execute("INSERT OR IGNORE INTO baits VALUES (?,?,?,?,?,?,?,?)", (bait_id, round_id, hk, i, t if isinstance(t, str) else "", group, owner, passed))
            cache.append((group, owner, sh))
            ids[(hk, i)] = bait_id
    store.db.commit()
    return ids


def arm(store, validator, round_id, day, providers):
    """Issue this validator's tokens for every bait of this round that passed the floor. Returns the token list for the round root."""
    seed = store.seed(validator)
    out = []
    for bait_id, hk, idx, text, group, passed in store.db.execute("SELECT bait_id, hotkey, idx, text, group_id, passed FROM baits WHERE round=?", (round_id,)).fetchall():
        if not passed:
            continue
        for prov in providers:
            for kind, name in baits.slots(text):
                tpl = f"{hk}:{idx}"
                tok = tokens.derive(seed, round_id, tpl, name, kind, prov)
                store.db.execute("INSERT OR IGNORE INTO tokens VALUES (?,?,?,?,?,?,?,?,?,?)", (tokens.token_id(tok), validator, round_id, day, bait_id, group, prov, name, kind, tpl))
                out.append(tok)
    store.db.commit()
    return out


# ---- fires ----
def record_fire(store, validator, token: str, day: int, seeds: dict):
    """seeds: {validator: seed} as revealed for checking. Accept only a token this validator issued, that re-derives from its seed,
    inside the window, and not seen before. Returns (accepted, reason)."""
    tid = tokens.token_id(token)
    r = store.db.execute("SELECT round, day, provider, slot, kind, template_id FROM tokens WHERE token_id=? AND validator=?", (tid, validator)).fetchone()
    if not r:
        return False, "unknown token"
    round_id, issued_day, prov, slot, kind, tpl = r
    if validator not in seeds or tokens.derive(seeds[validator], round_id, tpl, slot, kind, prov) != token:
        return False, "does not re-derive"
    if day - issued_day > WINDOW or day < issued_day:
        return False, "outside window"
    if store.db.execute("SELECT 1 FROM fires WHERE token_id=? AND validator=?", (tid, validator)).fetchone():
        return False, "already counted"
    store.db.execute("INSERT INTO fires VALUES (?,?,?)", (tid, validator, day)); store.db.commit()
    return True, prov


def confirmed_pairs(store, day):
    """{(group_id, provider): confirm_day} for pairs where QUORUM distinct validators had a fire, confirmed within the last WINDOW days."""
    rows = store.db.execute("""SELECT t.group_id, t.provider, t.validator, MIN(f.day) FROM fires f JOIN tokens t ON t.token_id=f.token_id AND t.validator=f.validator
                               GROUP BY t.group_id, t.provider, t.validator""").fetchall()
    by = {}
    for g, p, v, d in rows:
        by.setdefault((g, p), []).append(d)
    out = {}
    for k, ds in by.items():
        if len(ds) >= QUORUM:
            cd = sorted(ds)[QUORUM - 1]
            if cd <= day and day - cd < WINDOW:
                out[k] = cd
    return out


def bonus(store, day):
    """{miner: 0..1}. The group owner is credited, once per (group, provider), only for baits that passed the floor."""
    pairs = confirmed_pairs(store, day)
    cnt = {}
    for (g, p) in pairs:
        r = store.db.execute("SELECT owner, passed FROM baits WHERE bait_id=?", (g,)).fetchone()
        if r and r[1]:
            cnt[r[0]] = cnt.get(r[0], 0) + 1
    return {m: min(1.0, n / FULL_AT) for m, n in cnt.items()}


def final_scores(scores: dict, bonus_by_miner: dict, beta=BETA):
    return {m: s + (beta * bonus_by_miner.get(m, 0.0) if s >= FLOOR else 0.0) for m, s in scores.items()}
