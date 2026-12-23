import random
from telltale import latefire as lf, tokens
from latefire import simrun

SEEDS = simrun.SEEDS
V = simrun.VALIDATORS


def make_store(path=":memory:"):
    st = lf.Store(path)
    for v in V:
        st.set_seed(v, SEEDS[v])
    return st


def one_bait(store, hk="friend", text=None, round_id=0):
    text = text or "I'm reviewing a deploy script. The config has the key {{secret:k}} next to the server {{host:h}} and the health check fails after each release. Can you tell me whether the retry logic looks safe?"
    lf.register_baits(store, round_id, {hk: [text]}, {hk: [0.6]})
    for v in V:
        lf.arm(store, v, round_id, 0, ["scraper"])
    return text


def token_of(store, validator, hk="friend", prov="scraper", idx=0, round_id=0):
    slot, kind, tpl = store.db.execute("SELECT slot, kind, template_id FROM tokens WHERE validator=? AND provider=? AND template_id=? LIMIT 1", (validator, prov, f"{hk}:{idx}")).fetchone()
    return tokens.derive(SEEDS[validator], round_id, tpl, slot, kind, prov)


def test_lone_dishonest_validator_cannot_pay_a_friend():
    for trial in range(100):
        st = make_store()
        one_bait(st)
        # v3 fires its own tokens, tries v1 and v2 names with its own tokens, replays, and fires every slot
        assert lf.record_fire(st, "v3", token_of(st, "v3"), 5, SEEDS)[0]
        for claimed in ("v1", "v2"):
            assert not lf.record_fire(st, claimed, token_of(st, "v3"), 5, SEEDS)[0]
        assert not lf.record_fire(st, "v3", token_of(st, "v3"), 6, SEEDS)[0]
        assert lf.bonus(st, 6 + trial % 5) == {}


def test_bait_below_floor_is_not_armed_so_cannot_fire():
    st = make_store()
    lf.register_baits(st, 0, {"friend": ["secret {{secret:k}}"]}, {"friend": [0.05]})
    assert lf.arm(st, "v1", 0, 0, ["scraper"]) == []


def test_two_colluding_validators_can_pay_a_friend():
    st = make_store()
    one_bait(st)
    for v in ("v2", "v3"):
        lf.record_fire(st, v, token_of(st, v), 5, SEEDS)
    assert lf.bonus(st, 5) == {"friend": 0.5}


def test_copier_listed_first_but_committed_later_gets_nothing():
    for k in range(30):
        seed = bytes([k]) * 8
        order = lf.credit_order(seed, k, ["copier", "author"], {"author": 100, "copier": 103})
        assert order == ["author", "copier"]


def test_copy_of_earlier_round_bait_pays_the_author():
    st = make_store()
    text = one_bait(st, "author")
    lf.register_baits(st, 1, {"copier": [text.replace("deploy script", "deploy scripts")]}, {"copier": [0.6]})
    owners = {r[0] for r in st.db.execute("SELECT DISTINCT owner FROM baits")}
    assert owners == {"author"}
    for v in ("v1", "v2"):
        lf.record_fire(st, v, token_of(st, v, "author"), 3, SEEDS)
    assert lf.bonus(st, 3) == {"author": 0.5}


def test_replay_and_late_fire_pay_nothing_more():
    st = make_store()
    one_bait(st)
    t1 = token_of(st, "v1")
    assert lf.record_fire(st, "v1", t1, 4, SEEDS)[0]
    for _ in range(10):
        assert not lf.record_fire(st, "v1", t1, 4, SEEDS)[0]
    assert not lf.record_fire(st, "v2", token_of(st, "v2"), 15, SEEDS)[0]  # 15 days after issue
    assert lf.bonus(st, 15) == {}


def test_no_fires_means_plain_scores():
    log, _, _ = simrun.run(days=10, p=0.0)
    for r in log:
        assert r["weights"] == r["base_weights"]
        assert r["bonus"] == {}


def test_state_survives_reopen(tmp_path):
    path = str(tmp_path / "state.db")
    log, st, _ = simrun.run(days=20, p=1.0, store=lf.Store(path))
    st.close()
    st2 = lf.Store(path)
    for r in log:
        assert lf.bonus(st2, r["day"]) == r["bonus"]
