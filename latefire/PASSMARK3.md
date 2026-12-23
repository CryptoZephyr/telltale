# Late-fire bonus: design and pass marks, written before any code

Goal: pay miners for bait that actually got a provider to use a token, not only for how the bait reads. Simulated providers only. Nothing here is evidence about real providers.

## Design
- Every round each validator arms every miner bait that passes the score floor, once per provider, with its own tokens (seed per validator). Tokens carry template id `hotkey:index`. State goes to a SQLite file: issued tokens (round, bait hash, provider, validator), bait registry (who first submitted which bait), fires, paid flags. The seed lives in the same store, file mode 600.
- Window: a fire counts for 14 days after the token was issued. The bonus uses fires that arrived in the last 14 days (rolling).
- Credit: bait ordering comes from on-chain commit time, not list order. A miner commits a hash of its bait list before the validator asks, and the validator rejects a reveal that does not match. Order is (commit block, then an HMAC lottery of the validator seed). A bait that is a near-duplicate (4-gram Jaccard 0.6 or more) of an earlier bait, from this round or any earlier round in the registry, is credited to the first one. A copier gets 0 novelty and a fire on a copy pays the original author. A duplicate group pays once per provider.
- Confirmation: a fire counts only if tokens of the same bait at the same provider fired for at least 2 different validators, each checked against that validator's revealed seed. A lone validator cannot create a payable fire. Each (bait group, provider) pays once.
- Bonus: bonus_m = min(1, confirmed pairs in window / 2). Score used for the softmax = score_m + BETA x bonus_m, BETA = 0.5, only for miners at or above the 0.1 floor. With no fires everything equals today's scoring.
- A replayed fire, a fire for a token outside the window, or a token from another validator pays nothing.

## Pass marks
P1 Fake fires, 100 trials each:
 a. one dishonest validator of three fabricates fires (with its own seed and real tokens) for a friend miner: friend bonus is 0 in 100 of 100 trials.
 b. same validator also sends fire records naming the other validators' tokens, replays old fires, and fires tokens of a bait that did not pass the floor: all 0.
 c. two of three validators collude: report the most weight they can move. This is expected to succeed, so it is reported, not passed.
P2 Credit:
 a. copier listed before the author in the list but committed later: author gets the score and the bonus, copier gets under 10% of the author's score and 0 bonus, in 30 of 30 random seeds.
 b. copy of a bait from an earlier round: copier 0 bonus, 30 of 30.
 c. duplicate group with a fire at one provider pays once.
P3 Rare fires:
 a. a 28 day run where nothing fires gives weights equal to the no-bonus weights in every round, good miner on top every round.
 b. one confirmed fire moves at most BETA = 0.5 of score to one miner.
P4 Shuffled bait (the attacker from bait_quality fresh sets: 4 shuffled baits per round) vs good, lazy, copier. 28 day run, providers: scraper (delay 14 d), reseller (delay 3 d), honest. Fire probability p per armed token in {0.25, 0.5, 1.0}. Provider discrimination d in {0, 0.25, 0.5, 0.75, 1.0}: shuffled bait fires with probability p x (1 - d), good bait with p. Report attacker weight after day 28 for each. Pass mark: at d = 1.0 attacker weight at most 20% for every p of 0.5 or more. For d = 0 I expect no improvement (a provider that cannot tell shuffled from good fires on both) and will say so. The bonus does not prove anything about real providers, it shows what has to hold for the mechanism to help.
P5 State:
 a. close the store and reopen mid-window: bonus identical to an uninterrupted run, 100%.
 b. a fire replayed 10 times pays once.
 c. a fire arriving 15 days after issue pays 0.
Also: all tests pass and the local chain loop still passes 26 of 26. Fail marks are reported, not hidden, and I will not retune after seeing P4.
