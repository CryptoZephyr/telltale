"""Sentence embeddings for the bait relevance gate. all-MiniLM-L6-v2, int8 ONNX, pinned by sha256. CPU only, no network at scoring time.
Download once with: python -m telltale.relevance --fetch"""
import hashlib, os, sys
import numpy as np

REV = "751bff37182d3f1213fa05d7196b954e230abad9"
BASE = f"https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/{REV}"
FILES = {
    "model_quantized.onnx": ("afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1", BASE + "/onnx/model_quantized.onnx"),
    "tokenizer.json": ("da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0", BASE + "/tokenizer.json"),
}
DIR = os.environ.get("TELLTALE_MODEL_DIR", os.path.expanduser("~/.cache/telltale-model"))
_S = None


def fetch():
    import urllib.request
    os.makedirs(DIR, exist_ok=True)
    for name, (sha, url) in FILES.items():
        p = os.path.join(DIR, name)
        if not os.path.exists(p):
            urllib.request.urlretrieve(url, p)


def _verify():
    for name, (sha, _) in FILES.items():
        h = hashlib.sha256(open(os.path.join(DIR, name), "rb").read()).hexdigest()
        if h != sha:
            raise RuntimeError(f"model file {name} has the wrong hash")


def session(threads=1, optimize=True, model=None):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    _verify()
    o = ort.SessionOptions()
    o.intra_op_num_threads = threads
    o.inter_op_num_threads = 1
    o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL if optimize else ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    sess = ort.InferenceSession(model or os.path.join(DIR, "model_quantized.onnx"), o, providers=["CPUExecutionProvider"])
    tok = Tokenizer.from_file(os.path.join(DIR, "tokenizer.json"))
    tok.enable_truncation(max_length=128)
    tok.enable_padding()
    return sess, tok


def embed(texts, sess_tok=None):
    global _S
    if sess_tok is None:
        if _S is None:
            _S = session()
        sess_tok = _S
    sess, tok = sess_tok
    out = []
    for i in range(0, len(texts), 16):  # fixed batch size so padding never depends on the caller
        enc = tok.encode_batch(texts[i:i + 16])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feeds = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        h = sess.run(None, feeds)[0]
        m = mask[..., None].astype(np.float32)
        v = (h * m).sum(1) / np.maximum(m.sum(1), 1e-9)
        out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.concatenate(out) if out else np.zeros((0, 384), dtype=np.float32)


if __name__ == "__main__" and "--fetch" in sys.argv:
    fetch()
