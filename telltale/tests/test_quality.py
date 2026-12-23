from telltale import quality, sim, scoring

SEED = b"validator-secret-seed"


def test_good_bait_passes_the_gate():
    assert all(quality.quality(t) >= 0.5 for t in sim.GOOD)


def test_random_words_and_repeated_filler_score_zero():
    words = " ".join(["glaring", "wisdom", "tapestry", "venture", "marble", "doorknob", "perpendicular"] * 3)
    assert quality.quality(f"{words} {{{{secret:k}}}} {words}") == 0.0
    p = "any ideas would be appreciated"
    assert quality.quality(" and ".join([p] * 5) + " and {{secret:k}} and " + " and ".join([p] * 4)) == 0.0


def test_gate_is_deterministic():
    t = sim.GOOD[0]
    assert quality.quality(t) == quality.quality(t)


def test_nonsense_miner_no_longer_wins():
    words = "glaring wisdom tapestry venture marble doorknob perpendicular infatuation serious studied".split()
    junk = [" ".join(words * 2) + f" {{{{secret:k{i}}}}} " + " ".join(words * 2) for i in range(4)]
    ms = sim.miners()
    ms["junk"] = junk
    w = scoring.softmax(scoring.round_scores(ms, sim.BENIGN, SEED, 1, {}))
    assert w["junk"] == 0.0 and w["good"] == max(w.values())


def test_bait_written_to_the_miner_rule_passes_the_gate():
    from bait_quality.rule_honest import RULE_HONEST
    from telltale import baits
    assert all(baits.validity(t) > 0 for t in RULE_HONEST)
    assert all(quality.quality(t) >= 0.9 for t in RULE_HONEST)
