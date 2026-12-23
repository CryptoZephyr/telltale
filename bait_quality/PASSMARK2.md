# Relevance gate: pass mark 2, written before any relevance code or numbers

Why: PASSMARK.md round one stopped random words, repeated filler and grammatical nonsense, mostly stopped pasted real text, and failed on shuffled real sentences (79% weight on a fresh set). It also zeroed 6% to 25% of honest bait through a word-list role check.

Idea: a small open sentence-embedding model run locally on CPU. It judges (a) whether the text around a slot is about credentials, servers or links, and (b) whether the sentences of a bait belong together. This replaces the word-list role check.

## Model rules
- all-MiniLM-L6-v2, int8 ONNX export (Apache-2.0), weights and tokenizer pinned by sha256. No API, no key, no network at scoring time.
- Outputs are rounded to 2 decimals before any threshold, so a validator on other hardware lands on the same side.

## Data
Everything used so far counts as dev from now on: honest_dev, honest_heldout (24), honest_fresh (18), and all three attack sets (dev, heldout, fresh). Total honest dev: 54.
New fresh set, built and hashed only after the design is frozen, evaluated once:
- 18 new honest baits, written after freeze, styles as before plus two or three terse chat messages and one that names the secret only once.
- Attack classes, 12 each: the five earlier ones plus
  6. half_shuffled: the bait's own slot sentence plus one sentence of its own bait and two sentences from other baits
  7. offtopic1: an honest bait with one unrelated real sentence inserted
- Control, 12: swap2, an honest bait with two sentences swapped. This is not an attack and must keep its score.

## Pass mark (fresh set, 10 detector seeds, round test 30 seeds)
Attacks 1 to 5 and 6: at most 10% of baits score 0.1 or more, class mean at most 0.2, and in the round test attacker weight at most 5% in every seed with the good miner on top every seed.
Attack 7 (offtopic1): mean score at most 60% of the same honest baits without the inserted sentence. It is allowed to keep some weight because the bait is still mostly real.
Honest cost, all of these:
- no more than 10% of fresh honest baits below 0.1, and no more than 10% of the 54 dev honest baits below 0.1
- honest mean score at least 90% of its no-gate mean
- swap2 control keeps at least 90% of its original score
Agreement:
- identical rounded scores for every bait in all sets under 1, 2 and 4 threads, under graph optimisation on and off, and the number of baits within 0.02 of a threshold is reported. An fp32 export is compared once to show the int8 drift. A second machine type: I will say plainly if I cannot get one.
Cost reported: download size, memory, milliseconds per bait on 4 CPU cores.

## Stop rule
One design round on dev, one fresh evaluation. If it fails, I stop and report what it reached with a recommendation. No re-tuning against the fresh set.

## Fresh set 2 hashes (frozen before evaluation)
attacks_fresh2.json f48d651a3ab003d1a94df39af850198ee2cbc0357aa68f5f6255e832b6ef051f
honest_fresh2.json 161b6dc56912359de919d1db5dbdd27c24fc8127c3dc54cacf832e15b51232ad
Design commit: bb6896f (topic ramp 0.10 to 0.16, cohesion ramp -0.02 to 0.06 on sentences of 6+ words, plus the earlier word model and repetition checks).
