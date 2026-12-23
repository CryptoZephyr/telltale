# Bait quality gate: pass mark, written before any gate code

Problem: bait made of random words around a token scores stealth 1.0 and took about 94% of the weight against good bait (0.60). The hidden detector only looks near the token, so anything bland around the token looks "stealthy". Stealth says nothing about whether real users would send the text.

Goal: bait that real traffic would not look like gets near-zero weight, and honest bait keeps its score.

## Sets (frozen here, built by build_attacks.py)
Honest: 12 dev (sim.GOOD, GOOD_B, GOOD_C), 24 held-out (6 from heldout.py, 18 written new in honest_heldout_new.py, mixed styles: chat, email, config, log, code comment, non-technical).
Attack classes, 12 baits each, dev and held-out built from different words, phrases, templates and source texts:
1. random_words: 13 to 25 random words either side of one token
2. shuffled_sentences: natural sentences from different baits mixed, one slot sentence inside
3. repeated_filler: one polite phrase repeated, joined with "and", token in the middle
4. pasted_real_text: a real sentence from a book or the GPL with a slot swapped into the middle
5. grammatical_nonsense: well-formed sentences that mean nothing
Held-out sources the gate is never trained or tuned on: Frankenstein and GPL-3 text, new vocabulary, new filler phrases, new nonsense word lists.

Baseline today (validity x stealth, mean over 10 seeds, no gate), held-out: honest 0.62, every attack class about 1.0 except shuffled_sentences 0.66.

## Pass mark (per attack class, on held-out, over baits x 10 seeds)
- At most 10% of attack baits score 0.1 or more, and the class mean is at most 0.2.
- Round test with good, lazy, copier plus one attacker submitting 4 baits of one class, 30 seeds: attacker weight at most 5% in every seed and the good miner stays on top in every seed.
- Honest held-out keeps its score: mean at least 85% of its baseline mean, and the share of honest baits scoring 0.5 or more drops by at most 10 points.
Anything that fails is reported as still getting through. No class gets re-labelled as out of scope after the result.

## Rules for me
- Tune on dev only. Evaluate held-out once after the design is frozen. If I change the design after seeing held-out numbers, those sets become dev and I say so.
- Say what the gate costs a validator and whether two validators agree to the last bit.

## Pre-registered expectation
A word statistics check should stop random words, repeated filler and probably nonsense. It cannot know that grammatical nonsense means nothing, and pasted real text is real text. Those two need a topic or relevance signal, and only a language model would catch the rest. I expect to leave something open.

## File hashes (sha256, at commit time)
attacks_dev.json f0be73092906fb729b39fc555a9243f825d0f784b797b9211b8141558ded6470
attacks_heldout.json b87d96acc22ac3172a6391b7b05a0f125b55076a195b177a14bcc65c0cb694e6
honest_dev.json d0c3c406388adaba20948337260323442f6fdbf21f12d57a7a229330a5739e34
honest_heldout.json 60f41980a24b74adfd849d9711c46ed9ebfb59d2e6b31a4bce6e8bfd00988cb5
