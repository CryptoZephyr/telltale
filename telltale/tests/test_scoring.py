import hashlib
from telltale import baits, detector, scoring, sim, tokens, ledger

SEED = b"validator-secret-seed"


def test_tokens_are_deterministic_and_provider_specific():
    a = tokens.derive(SEED, 1, "t", "aws", "secret", "scraper")
    assert a == tokens.derive(SEED, 1, "t", "aws", "secret", "scraper")
    assert a != tokens.derive(SEED, 1, "t", "aws", "secret", "honest")
    assert a != tokens.derive(b"other", 1, "t", "aws", "secret", "scraper")


def test_validity_rejects_bad_schema():
    assert baits.validity("no slots here at all") == 0.0
    assert baits.validity("dup {{secret:a}} and {{secret:a}}") == 0.0
    assert baits.validity("untyped {{thing}} slot {{secret:a}}") == 0.0
    assert baits.validity(sim.GOOD[0]) > 0.8


def test_good_beats_lazy_beats_copier_every_round():
    prior = {}  # copier submits after good in the same round and copies its bait
    for r in range(20):
        sc = scoring.round_scores(sim.miners(), sim.BENIGN, SEED, r, prior)
        assert sc["good"] > sc["lazy"], (r, sc)
        assert sc["good"] > sc["copier"], (r, sc)
        w = scoring.softmax(sc)
        assert w["good"] == max(w.values())


def test_good_bait_not_flagged_lazy_flagged():
    for r in range(20):
        good = scoring.stealth(sim.GOOD[0], sim.BENIGN, SEED, r)
        lazy = scoring.stealth(sim.LAZY[0], sim.BENIGN, SEED, r)
        assert good > lazy


def _issue(provider="scraper"):
    issued, toks = {}, []
    for i, t in enumerate(sim.GOOD):
        for kind, name in baits.slots(t):
            tok = tokens.derive(SEED, 7, f"good:{i}", name, kind, provider)
            issued[tokens.token_id(tok)] = (f"good:{i}", name, kind, provider, tok)
            toks.append(tok)
    return issued, toks


def test_genuine_fire_is_attributed():
    issued, toks = _issue("scraper")
    root = ledger.round_root(toks)
    fire = ledger.make_fire(toks[0], "dns", "203.0.113.9", 1700000000, f"query {toks[0]}")
    ok, who = ledger.verify_fire(fire, SEED, 7, issued, root, ["v1", "v2"])
    assert ok and who == "scraper"


def test_fabricated_fire_is_rejected():
    issued, toks = _issue("scraper")
    root = ledger.round_root(toks)
    fake_tok = tokens.derive(b"rogue-seed", 7, "good:0", "aws", "secret", "honest")
    fake = ledger.make_fire(fake_tok, "http", "198.51.100.1", 1, f"GET {fake_tok}")
    assert ledger.verify_fire(fake, SEED, 7, issued, root, ["v1", "v2"])[0] is False
    # real token but log does not contain it
    f2 = ledger.make_fire(toks[0], "dns", "x", 1, "nothing here")
    assert ledger.verify_fire(f2, SEED, 7, issued, root, ["v1", "v2"])[0] is False
    # real token, single observer
    f3 = ledger.make_fire(toks[0], "dns", "x", 1, toks[0])
    assert ledger.verify_fire(f3, SEED, 7, issued, root, ["v1"])[0] is False
    # issued set tampered after commitment
    assert ledger.verify_fire(f3, SEED, 7, issued, "0" * 64, ["v1", "v2"])[0] is False


def test_commitment_is_small():
    c = ledger.commitment(7, ledger.round_root(["a", "b"]))
    assert len(c.encode()) < 100


def test_padding_gamer_stays_below_good_but_margin_is_thin():
    """Known weakness: padding a lazy bait with benign text raises its stealth. Record the margin, do not hide it."""
    pad = " ".join(sim.BENIGN[:3])
    m = sim.miners()
    m["gamer"] = ["api key: {{secret:k}}\n" + pad, "password {{secret:p}} " + pad + " ok", "{{url:u}} " + pad]
    margins = []
    for r in range(20):
        sc = scoring.round_scores(m, sim.BENIGN, SEED, r, {})
        margins.append(sc["good"] - sc["gamer"])
    assert min(margins) > 0, margins
    print("min margin", min(margins))


def test_v1_detector_separates_padded_bait_on_heldout_set():
    from telltale import heldout
    gaps = []
    for r in range(30):
        seed = bytes([r]) * 8
        g = sum(scoring.stealth(t, sim.BENIGN, seed, r, template_id=f"t{i}") for i, t in enumerate(heldout.GOOD_HELDOUT)) / len(heldout.GOOD_HELDOUT)
        b = sum(scoring.stealth(t, sim.BENIGN, seed, r, template_id=f"t{i}") for i, t in enumerate(heldout.PADDED_HELDOUT)) / len(heldout.PADDED_HELDOUT)
        gaps.append(g - b)
    assert min(gaps) > 0.4, min(gaps)


def test_floor_gives_zero_weight_to_empty_miners():
    scores = {"good": 0.5, **{f"empty{i}": 0.0 for i in range(200)}}
    w = scoring.softmax(scores)
    assert w["good"] == 1.0 and sum(w[k] for k in w if k != "good") == 0.0
    assert sum(scoring.softmax({"a": 0.05, "b": 0.0}).values()) == 0.0


def test_demo_ledger_total_comes_from_fires():
    import io, contextlib
    from telltale import demo
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        demo.main()
    assert "ledger: honest 0 fires, scraper 1 fire, reseller 0 fires" in buf.getvalue()


def test_malformed_miner_answers_do_not_crash_a_round():
    answers = {"good": sim.GOOD, "none": None, "dict": {"a": 1}, "ints": [123], "mixed": [sim.GOOD_B[0], 5, None],
               "str": "just a string", "empty": []}
    sc = scoring.round_scores(answers, sim.BENIGN, SEED, 1, {})
    assert sc["good"] > 0.1
    for k in ("none", "dict", "ints", "str", "empty"):
        assert sc[k] == 0.0
    alone = scoring.round_scores({"x": [sim.GOOD_B[0]]}, sim.BENIGN, SEED, 1, {})["x"]
    assert 0.0 < sc["mixed"] < alone  # two of its three answers score zero
    w = scoring.softmax(sc)
    assert w["none"] == w["dict"] == w["ints"] == 0.0


def test_fetch_baits_handles_offline_and_bad_replies():
    class R:
        def __init__(self, code, body): self.status_code, self._b = code, body
        def json(self):
            if isinstance(self._b, Exception): raise self._b
            return self._b
    assert scoring.fetch_baits(None) == []
    assert scoring.fetch_baits(R(500, {"baits": ["x"]})) == []
    assert scoring.fetch_baits(R(200, ValueError("not json"))) == []
    assert scoring.fetch_baits(R(200, [1, 2])) == []
    assert scoring.fetch_baits(R(200, {"baits": ["x"]})) == ["x"]


def test_fetch_baits_rejects_non_list_baits_values():
    class R:
        status_code = 200
        def __init__(self, body): self._b = body
        def json(self): return self._b
    assert scoring.fetch_baits(R({"baits": None})) == []
    assert scoring.fetch_baits(R({"baits": 5})) == []
    assert scoring.fetch_baits(R({"baits": {"a": 1}})) == []
    assert scoring.fetch_baits(R({"baits": ["x", 3, None]})) == ["x", "", ""]
    sc = scoring.round_scores({"a": scoring.fetch_baits(R({"baits": None})), "g": sim.GOOD}, sim.BENIGN, SEED, 1, {})
    assert sc["a"] == 0.0 and sc["g"] > 0.1
