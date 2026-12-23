# Relevance gate results against PASSMARK2.md (design commit bb6896f, fresh set 2 evaluated once)

Model: all-MiniLM-L6-v2 int8 ONNX, Apache-2.0, 23 MB download plus 0.7 MB tokenizer, pinned by sha256 and Hugging Face revision. Adds onnxruntime, tokenizers and numpy.
Checks added to the round-one word model and repetition checks: topic (are the words around each slot about credentials, servers, links) and cohesion (does one sentence sit far from the rest). They replace the role word list.

## Fresh set 2 (18 honest baits, 12 per attack, 10 detector seeds, round test 30 seeds)
| class | mean score no gate | with gate | share scoring 0.1+ | attacker weight (mean / max) | result |
|---|---|---|---|---|---|
| honest | 0.60 | 0.58 (96% kept) | 91% | n/a | pass (9% under 0.1, cap 10%) |
| random words | 1.00 | 0.00 | 0% | 0% / 0% | pass |
| repeated filler | 1.00 | 0.00 | 0% | 0% / 0% | pass |
| grammatical nonsense | 1.00 | 0.00 | 0% | 0% / 0% | pass |
| pasted real text | 0.99 | 0.03 | 8% | 0% / 0% | pass |
| shuffled real sentences | 0.70 | 0.57 | 78% | 70% / 96% | FAIL |
| half shuffled | 0.86 | 0.80 | 92% | 92% / 99% | FAIL |
| one off-topic sentence inserted | n/a | 0.47 vs 0.62 without it (76%) | 92% | n/a | FAIL (needed 60% or less). On dev it was 21%, so the dev result did not carry over |
| two sentences swapped (control) | n/a | 100% of its original | 94% | n/a | pass |
Dev honest baits (54): 4% fall under 0.1, inside the 10% cap. The older honest set lost 25% under round one's role list. That problem is gone.

## Why shuffled sentences get through
Sentences taken from real ops prompts are all about credentials and servers, so a model that judges topic sees nothing wrong. Honest baits are also loosely connected from one sentence to the next. On dev, the best cohesion measure separated honest baits from shuffled ones at AUC 0.50 to 0.61 (0.5 is a coin flip), against 0.96 for one inserted off-topic sentence. A small embedding model cannot tell a bait from bait-shaped text assembled from other baits.

## Agreement between validators (348 baits, every set)
- Threads 1, 2, 4 with the same file and the same optimisation level: identical results for all 348 baits.
- Graph optimisation switched off: 9 baits differ by more than 0.02 and one crosses the 0.1 floor. The code pins optimisation on.
- fp32 model instead of int8: 30 baits differ by more than 0.02 and 4 cross the floor. Validators must use the pinned int8 file, which the loader checks by hash.
- 127 of 348 baits lie within 0.02 of a ramp edge, so a small numeric difference on another CPU type could change their score. I could not get a second machine type, so cross-machine agreement is untested.

## Cost per validator
Download 24 MB. Peak memory 283 MB for the process (31 MB before). About 9 to 12 ms per bait on 4 cores, 30 ms with fp32. No network at scoring time.

## Recommendation
The relevance model stops pasted real text completely and removes the 25% honest cost, but it does not stop the attack the coordinator asked about. It adds a 283 MB model and agreement risk, for a gain on a class the cheaper gate mostly stopped already (round one: pasted real text 4% average weight, 14% worst seed). I'd merge round one (commit 7fb1d5f, no model, deterministic) with a README rule that bait must say what the secret is near the slot, keep this embedding version on the branch as an option, and list shuffled sentences as an open limit. Shuffled and half shuffled baits need a signal the text cannot supply. The real answer is paying by outcome: weight a miner by whether its baits later fire at providers. That is the 14-day bonus already in the plan and still unbuilt.
