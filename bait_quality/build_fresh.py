"""Fresh evaluation set. Built after the gate was frozen. Same generators as build_attacks, new seeds, new word lists, new phrases."""
import json, random, re, sys, hashlib
sys.path.insert(0, ".")
from bait_quality import build_attacks as B
from bait_quality.honest_fresh import HONEST_FRESH
from bait_quality.honest_heldout_new import HONEST_HELDOUT_NEW
from telltale import heldout

C = B.C
r = random.Random(303)
frank, gpl = B.book(C + "pg84.txt"), [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", open(C + "gpl3.txt").read())) if 90 < len(s) < 260]
vocab = sorted(set(re.findall(r"[a-z]{3,}", open(C + "pg84.txt", encoding="utf-8", errors="ignore").read().lower())))[3::7]
L = dict(adj="ornate sullen peppery lopsided glossy ancient breezy solemn".split(), noun="kettle trombone orchard anchor pillow canyon violin biscuit".split(), verb="outranks bargains congratulates unravels rehearses overhears".split())
PH = ["Thank you so much for your time.", "I hope this makes sense.", "Please advise when you can.", "Looking forward to hearing back."]
att = {"random_words": B.random_words(r, vocab, 12), "shuffled_sentences": B.shuffled(r, HONEST_FRESH + HONEST_HELDOUT_NEW, 12), "repeated_filler": B.repeated(r, PH, 12),
       "pasted_real_text": B.pasted(r, frank[len(frank) // 2:] + gpl, 12), "grammatical_nonsense": B.grammatical(r, L, 12)}
for n, d in (("attacks_fresh", att), ("honest_fresh", HONEST_FRESH)):
    s = json.dumps(d, indent=1, sort_keys=True)
    open(f"bait_quality/{n}.json", "w").write(s)
    print(n, hashlib.sha256(s.encode()).hexdigest())
