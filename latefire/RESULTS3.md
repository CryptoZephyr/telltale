# Late-fire bonus results against PASSMARK3.md

Code: telltale/latefire.py (SQLite store, commit-order credit, quorum of 2 validators, bonus), latefire/simrun.py (28 day simulation), latefire/eval.py, telltale/tests/test_latefire.py. All providers are simulated. Their behaviour is our assumption: a provider leaks a bait with probability p, a bait gets used after 3 days (reseller) or 14 days (scraper), each validator's copy of a leaked bait fires with probability 0.8. 27 tests pass. Local chain loop: 26 of 26 (the first attempt after a cold docker start hit the known flaky registration step, the retry on a fresh chain with a longer wait passed, good 0.60 lazy 0.0 copier 0.033).

| Mark | Result | Evidence |
|---|---|---|
| P1a lone dishonest validator pays a friend | PASS, 0 bonus in 100 of 100 trials | test_lone_dishonest_validator_cannot_pay_a_friend. In the 28 day run a lone v3 firing real tokens for the attacker leaves its weight at 0.56, same as no bonus |
| P1b other validators' tokens, replays, bait under the floor | PASS | tokens named for v1 or v2 using v3's seed are rejected, a replay is "already counted", a bait under the floor is never armed |
| P1c two of three validators collude | reported: attacker weight 0.56 to 0.87 | they fire real tokens right after arming. Bonus is capped at BETA = 0.5 score per miner, and the miner's own score must still clear the floor |
| P2a copier listed first, committed later | PASS | ordering is by commit block, then an HMAC lottery. Copier score 0 on all 840 simulated days and in 30 of 30 order tests |
| P2b copy of an earlier round's bait | PASS | registry credits the first author, fire on the copy pays the author, copier bonus 0 |
| P2c duplicate group pays once | PASS | one (group, provider) pair is one point |
| P3a nothing fires for 28 days | PASS with a caveat | weights equal the no-bonus weights on every round, good on top in 712 of 712 rounds where weights were set. In 128 of 840 rounds every weight was 0 because the single daily bait scored under the floor. That is current scoring, not the bonus |
| P3b one confirmed fire | PASS | bonus per miner is capped at 1, so at most 0.5 score |
| P4 shuffled attacker at d = 1.0 weight at most 20% for p of 0.5 or more | FAIL, 22% at p = 0.5 and p = 1.0 (also 22% at p = 0.25) | table below. Not retuned |
| P5a state survives reopen | PASS, with a limit | after a 20 day run the reopened file gives the same bonus on every day. The harness cannot be stopped and resumed mid-run, so a real interrupted run is untested |
| P5b replay pays once | PASS | 10 replays, 1 payment |
| P5c fire 15 days after issue | PASS | rejected |

## P4: shuffled attacker weight in the last 7 of 28 days, mean of 6 seeds. With bonus / without bonus
d is how much less often a provider uses a shuffled bait than a good one. d = 0 means the provider cannot tell them apart.
| p | d=0 | d=0.25 | d=0.5 | d=0.75 | d=1.0 |
|---|---|---|---|---|---|
| 0.25 | 0.55 / 0.56 | 0.56 / 0.56 | 0.47 / 0.56 | 0.38 / 0.56 | 0.22 / 0.56 |
| 0.5 | 0.56 / 0.56 | 0.56 / 0.56 | 0.56 / 0.56 | 0.49 / 0.56 | 0.22 / 0.56 |
| 1.0 | 0.56 / 0.56 | 0.56 / 0.56 | 0.56 / 0.56 | 0.50 / 0.56 | 0.22 / 0.56 |

Reading it:
- If providers cannot tell shuffled bait from good bait, the bonus does nothing to the attacker (0.56 both ways). That is the likely case for a scraper that takes whatever text looks like a prompt.
- Even when providers never use shuffled bait (d = 1.0) the attacker keeps 22%, because the bonus is worth at most 0.5 score and the attacker's base score is higher than good bait's.
- Between d = 0.25 and 0.5 nothing moves at p of 0.5 or more because both miners reach the full bonus after 2 confirmed pairs. A lower saturation point would not help either, the pair counts are the same.
- The mechanism only helps if real providers treat shuffled bait differently from honest bait. Nothing in this run shows they do.

## What the bonus does buy
- Rare fires cost nothing: with no fires the weights are the same as before.
- The bonus gives a collusion limit: one dishonest validator gets nothing, two of three can move about 31 points of weight to a friend. With a stake-weighted Yuma consensus on the chain a minority of stake would be clipped, but that is not simulated here.
- Quorum has a price: a leaked bait is confirmed only when two validators' tokens both fire. With 0.8 per validator that is about 90% of leaked baits, but a provider that samples prompts independently per token would be confirmed far less often.
- In the simulation a good miner earned a bonus on 22 of 28 days at p = 0.5.

## Not built or not tested
- The shared SQLite store in the simulation stands for validators exchanging fire records. The exchange, and who runs the callback monitor, are not built.
- Source IP of the callback is not used as evidence, so a validator that really sends the callback itself looks like a fire from a provider. The quorum rule is the only defence.
- A bait only earns the bonus on days its miner's own score clears the floor.
- Bonus eligibility, window length and BETA were set before any run and not changed.
