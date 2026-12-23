"""Fresh evaluation set 2, built after the relevance design was frozen. New seeds, new word lists, new books (Sherlock Holmes, Alice)."""
import json, random, re, sys, hashlib
sys.path.insert(0, ".")
from bait_quality import build_attacks as B, build_rel_sets as X
from bait_quality.honest_fresh2 import HONEST_FRESH2 as H

C = B.C
r = random.Random(505)
sher, alice = B.book(C + "pg1661.txt"), B.book(C + "pg11.txt")
vocab = sorted(set(re.findall(r"[a-z]{3,}", open(C + "pg11.txt", encoding="utf-8", errors="ignore").read().lower())))[2::5]
L = dict(adj="frosty bashful rickety radiant moody stubborn velvet quirky".split(), noun="lantern accordion meadow turnip scaffold harbour parrot blanket".split(), verb="overturns whispers bargains chaperones mislays outwits".split())
PH = ["Cheers and thanks again.", "Just wanted to follow up.", "Many thanks for the help.", "Hope you are well."]
pool_old = json.load(open("bait_quality/honest_dev.json")) + json.load(open("bait_quality/honest_heldout.json")) + json.load(open("bait_quality/honest_fresh.json"))
ot, otb = X.offtopic1(r, H, sher, 12)
sw, swb = X.swap2(r, H, 12)
att = {"random_words": B.random_words(r, vocab, 12), "shuffled_sentences": B.shuffled(r, H + pool_old, 12), "repeated_filler": B.repeated(r, PH, 12),
       "pasted_real_text": B.pasted(r, sher + alice, 12), "grammatical_nonsense": B.grammatical(r, L, 12),
       "half_shuffled": X.half_shuffled(r, H + pool_old, 12), "offtopic1": ot, "offtopic1_base": otb, "swap2": sw, "swap2_base": swb}
for n, d in (("attacks_fresh2", att), ("honest_fresh2", H)):
    s = json.dumps(d, indent=1, sort_keys=True)
    open(f"bait_quality/{n}.json", "w").write(s)
    print(n, hashlib.sha256(s.encode()).hexdigest())
