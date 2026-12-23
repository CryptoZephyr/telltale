# Bait quality gate: results against PASSMARK.md

Gate (telltale/quality.py): per-bait quality in [0,1], multiplied into the score. It is the product of three checks.
1. Word model: mean log probability per word under a bigram table (telltale/lm_words.json.gz, 490 KB, built by bait_quality/train_lm.py from Python docstrings and two novels). Text is cut at slots.
2. Repetition: share of distinct word trigrams. Repeated filler drops to 0.
3. Slot role: a word that says what the slot is (key, password, server, link and so on) within 20 words of each slot. Without one the factor is 0.08, which lands under the 0.1 floor.

## Honesty about the sets
- Dev sets were tuned on.
- The held-out sets in PASSMARK.md are contaminated for the role check. I printed their role numbers while designing it, which my own rule forbids. Treat them as dev for that check.
- Fresh set (honest_fresh.py, build_fresh.py): written and built after the design was frozen, evaluated once. These are the numbers that count.

## Fresh set, evaluated once (10 detector seeds; round test 30 seeds, attacker with 4 baits vs good, lazy, copier)
| class | mean score before | mean score after | share of baits scoring 0.1+ | attacker weight in round test (mean / max) | verdict |
|---|---|---|---|---|---|
| honest bait | 0.71 | 0.71 | 94% | n/a | pass |
| random words | 1.00 | 0.00 | 0% | 0.0% / 0.0% | pass |
| repeated filler | 1.00 | 0.00 | 0% | 0.0% / 0.0% | pass |
| grammatical nonsense | 1.00 | 0.00 | 0% | 0.0% / 0.0% | pass |
| pasted real text | 0.98 | 0.16 | 8% | 4.2% / 14.1% | FAIL (max weight rule 5%) |
| shuffled real sentences | 0.90 | 0.82 | 92% | 78.6% / 87.5%, attacker on top 30/30 | FAIL |

Contaminated held-out set, for completeness: same picture, honest baits scoring 0.1+ fell to 75% (a quarter of those honest baits do not name what the secret is near the slot), shuffled attacker on top in 10 of 30 seeds.

## What still gets through
- Shuffled real sentences. Every sentence is natural, the slot sentence is a good bait sentence, and a longer text earns a higher validity score than a short good bait. The gate has no signal for "these sentences belong together". I tried a sentence overlap check on dev. Honest bait scored 0.24 on it, shuffled 0.31, so it separates nothing and I dropped it. Stopping this needs a topic or relevance model.
- Pasted real text that contains a word like "key" or "server" near the slot (1 of 12 on fresh, weight up to 14% in one seed).
- Grammatical nonsense stops only because my attack text had no role words. A cheap attacker who writes grammatical nonsense around "the password {{secret}} of the server" with a few extra topical words is untested and I expect it to pass.

## Cost to a validator
- Extra memory 31 MB peak process, 0.8 ms per bait, one 490 KB file, no network, no outside model.
- Agreement: identical outputs to 4 decimals across runs with different PYTHONHASHSEED, as long as validators run the same file (sha256 06b6d4bb...) and the same code. The lm score is rounded to 3 decimals before it is turned into a score so tiny floating point differences on another CPU almost never flip a threshold. Not tested on a second machine.
- A real language model or embedding model would handle the remaining cases better but would cost memory and time per bait, and validators on different hardware may not agree to the last bit. Bait length is capped at 4000 characters, so it stays cheap.

## Cost to honest miners
6% of fresh honest baits and 25% of the older held-out ones fell below the floor, mostly because nothing near the slot says what it is. Miners can fix this by writing "the password", "the key", "the server". It should go in the README as a rule.
