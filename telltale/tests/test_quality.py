from telltale import quality, sim, scoring

SEED = b"validator-secret-seed"


def test_good_bait_passes_the_gate():
    qs = [quality.quality(t) for t in sim.GOOD]
    assert sum(qs) / len(qs) >= 0.5 and min(qs) > 0.1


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
