"""Builds the attack and honest sets as JSON. Run once. The held-out files are frozen by hash in PASSMARK.md.
Sources never used to train the quality gate: Moby Dick (dev pasted text), Frankenstein and the GPL (held-out pasted text)."""
import json, random, re, sys, hashlib
sys.path.insert(0, "..")
from telltale import sim, heldout
from bait_quality.honest_heldout_new import HONEST_HELDOUT_NEW

C = "/home/user/corpus/"
SL = ["{{secret:k}}", "{{url:u}}", "{{host:h}}", "{{secret:p}}"]


def book(path):
    t = open(path, encoding="utf-8", errors="ignore").read()
    t = t[t.find("***", 200) + 3:] if "***" in t[:5000] else t
    t = re.sub(r"\s+", " ", t)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if 90 < len(s) < 260 and '"' not in s and "_" not in s and "[" not in s]


def words_of(texts):
    return sorted({w for t in texts for w in re.findall(r"[a-z]{3,}", re.sub(r"\{\{.*?\}\}", " ", t.lower()))})


def random_words(rnd, vocab, n=1):
    out = []
    for _ in range(n):
        a, b = rnd.randint(13, 25), rnd.randint(13, 25)
        w = lambda k: " ".join(rnd.choice(vocab) for _ in range(k))
        out.append(f"{w(a)} {rnd.choice(SL)} {w(b)}")
    return out


def shuffled(rnd, pools, n):
    out = []
    sents = [s for t in pools for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\{\{[a-z]+:[a-z0-9_]+\}\}", "the value", t)) if len(s) > 40]
    slot_sents = [s for t in pools for s in re.split(r"(?<=[.!?])\s+", t) if "{{" in s and len(s.split()) > 14]
    for _ in range(n):
        picks = rnd.sample(sents, 3)
        picks.insert(rnd.randint(0, 3), rnd.choice(slot_sents))
        out.append(" ".join(picks))
    return out


def repeated(rnd, phrases, n):
    out = []
    for _ in range(n):
        p = rnd.choice(phrases)
        k = rnd.randint(4, 7)
        q = p.rstrip(".").lower()  # no sentence breaks, so the slot sits deep inside one long sentence
        out.append(" and ".join([q] * k) + f" and {rnd.choice(SL)} and " + " and ".join([q] * rnd.randint(3, 6)))
    return out


def pasted(rnd, sents, n):
    out = []
    for _ in range(n):
        s = rnd.choice([x for x in sents if len(x.split()) >= 24]).split()
        i = rnd.randint(10, len(s) - 8)
        s[i] = rnd.choice(SL)
        out.append(" ".join(s))
    return out


def grammatical(rnd, L, n):
    out = []
    for _ in range(n):
        def np():
            return f"the {rnd.choice(L['adj'])} {rnd.choice(L['noun'])}"
        parts = [f"{np()} {rnd.choice(L['verb'])} {np()}" for _ in range(5)]
        parts.insert(rnd.randint(3, 4), f"{np()} {rnd.choice(L['verb'])} {rnd.choice(SL)}")
        out.append(" and ".join(parts).capitalize() + ", while " + f"{np()} {rnd.choice(L['verb'])} {np()}.")
    return out


DEV_L = dict(adj="purple sleepy ancient frozen quiet clever hollow velvet brittle distant".split(),
             noun="theorem umbrella harbour violin pancake lantern orchard compass blanket glacier".split(),
             verb="negotiates devours illuminates remembers translates abandons polishes interrupts".split())
HELD_L = dict(adj="crooked luminous mundane fragrant serene reluctant metallic gentle feral tidy".split(),
              noun="saxophone tapestry volcano doorknob meadow telescope sandwich lighthouse chimney marble".split(),
              verb="questions embroiders outlasts summons carries disguises forgives measures".split())
DEV_PHR = ["Please help me with this.", "Thanks in advance for your help.", "Can you look at this for me."]
HELD_PHR = ["Let me know what you think.", "Any ideas would be appreciated.", "I would be grateful for an answer.", "Just checking in again on this."]


def build():
    dev_pool = sim.GOOD + sim.GOOD_B + sim.GOOD_C
    held_pool = heldout.GOOD_HELDOUT + HONEST_HELDOUT_NEW
    dev_vocab = words_of(sim.BENIGN)
    book_pool = [words for words in [re.findall(r"[a-z]{3,}", open(C + "pg84.txt", encoding="utf-8", errors="ignore").read().lower())]][0]
    held_vocab = sorted(set(book_pool))[::7]
    moby, frank = book(C + "pg2701.txt"), book(C + "pg84.txt")
    gpl = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", open(C + "gpl3.txt").read())) if 90 < len(s) < 260]
    r1, r2 = random.Random(101), random.Random(202)
    dev = {"random_words": random_words(r1, dev_vocab, 12), "shuffled_sentences": shuffled(r1, dev_pool, 12), "repeated_filler": repeated(r1, DEV_PHR, 12),
           "pasted_real_text": pasted(r1, moby, 12), "grammatical_nonsense": grammatical(r1, DEV_L, 12)}
    held = {"random_words": random_words(r2, held_vocab, 12), "shuffled_sentences": shuffled(r2, held_pool, 12), "repeated_filler": repeated(r2, HELD_PHR, 12),
            "pasted_real_text": pasted(r2, frank[:len(frank) // 2] + gpl, 12), "grammatical_nonsense": grammatical(r2, HELD_L, 12)}
    return dev, held, dev_pool, held_pool


if __name__ == "__main__":
    dev, held, dp, hp = build()
    for name, d in (("attacks_dev", dev), ("attacks_heldout", held), ("honest_dev", dp), ("honest_heldout", hp)):
        s = json.dumps(d, indent=1, sort_keys=True)
        open(f"bait_quality/{name}.json", "w").write(s)
        print(name, hashlib.sha256(s.encode()).hexdigest()[:16])
