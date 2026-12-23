"""Trains the word bigram table used by telltale/quality.py. Corpus: Python stdlib docstrings (technical prose),
Pride and Prejudice and A Tale of Two Cities (general prose). Never sees the attack sources (Moby Dick, Frankenstein, GPL)."""
import ast, collections, glob, gzip, json, re, sys, sysconfig
sys.path.insert(0, ".")
from telltale.quality import words

texts = []
for f in glob.glob(sysconfig.get_paths()["stdlib"] + "/**/*.py", recursive=True):
    if "/test" in f or "site-packages" in f:
        continue
    try:
        tree = ast.parse(open(f, encoding="utf-8").read())
    except Exception:
        continue
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            d = ast.get_docstring(n)
            if d:
                texts.append(d)
for b in ("pg1342", "pg98"):
    t = open(f"/home/user/corpus/{b}.txt", encoding="utf-8", errors="ignore").read()
    texts.append(t[t.find("***", 200):])
uni, bi = collections.Counter(), collections.Counter()
n = 0
for t in texts:
    for sent in re.split(r"(?<=[.!?])\s+|\n\s*\n", t):
        w = words(sent)
        n += len(w)
        uni.update(w)
        bi.update(zip(["<s>"] + w, w + ["</s>"]))
vocab = {w for w, c in uni.items() if c >= 3}
keep_bi = {f"{a} {b}": c for (a, b), c in bi.items() if c >= 3 and a in vocab and b in vocab}
out = {"n": n, "uni": {w: uni[w] for w in vocab}, "bi": keep_bi}
with gzip.open("telltale/lm_words.json.gz", "wt", encoding="utf-8", compresslevel=9) as f:
    json.dump(out, f, sort_keys=True, separators=(",", ":"))
print(len(texts), "docs", n, "tokens", len(vocab), "vocab", len(keep_bi), "bigrams")
