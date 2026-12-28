"""studio_names.py - the model names and load settings the 12/28 runs need. Without --apply it only shows what would change.

Adds, never edits: three names (aliases) and the load settings of two model files, the same ones UD-IQ2_XXS has.
Needs UNSLOTH_API_KEY. Run it only when nobody else uses the model program."""
import json
import os
import sys
import urllib.request

BASE = "http://127.0.0.1:8888/api/settings/"
QWEN = "unsloth/Qwen4-35B-A3B-GGUF:"
Q64 = {"max_seq_length": 65536, "kv_cache_dtype": "q8_0"}
NAMES = [
    {"name": "qwen4-xs-64k", "model": QWEN + "UD-IQ2_XS", "load_settings": Q64},
    {"name": "qwen4-s-64k", "model": QWEN + "UD-IQ2_S", "load_settings": Q64},
    {"name": "inkling-f16", "model": "unsloth/Inkling-2-Mini-GGUF:UD-Q3_K_XL",
     "load_settings": {"max_seq_length": 31488, "kv_cache_dtype": "f16", "speculative_type": "ngram-mod"}},
]


def call(path, body=None):
    req = urllib.request.Request(BASE + path, method="PUT" if body else "GET",
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + os.environ["UNSLOTH_API_KEY"],
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    apply = "--apply" in sys.argv[1:]
    now = call("model-aliases")
    have = {a["name"]: a for a in now["aliases"]}
    for n in NAMES:
        if n["name"] in have and {k: have[n["name"]].get(k) for k in n} != n:
            print("STOP: the name %s exists with other settings" % n["name"])
            return 1
    new = [n for n in NAMES if n["name"] not in have]
    print("names to add:", [n["name"] for n in new])
    over = call("openai-auto-switch/overrides")["overrides"]
    like = over[QWEN + "UD-IQ2_XXS"]
    print("load settings of UD-IQ2_XXS:", like)
    todo = [QWEN + q for q in ("UD-IQ2_XS", "UD-IQ2_S") if QWEN + q not in over]
    print("same settings for:", todo)
    if not apply:
        print("NOTHING CHANGED (add --apply)")
        return 0
    if new:
        call("model-aliases", {"aliases": now["aliases"] + new, "revision": now["revision"]})
    for m in todo:
        call("openai-auto-switch/overrides", dict(like, model_id=m))
    after = call("openai-auto-switch/overrides")["overrides"]
    names = [a for a in call("model-aliases")["aliases"]]
    good = all(after.get(QWEN + q) == like for q in ("UD-IQ2_XS", "UD-IQ2_S")) and names == now["aliases"] + new
    good = good and all(after.get(k) == v for k, v in over.items())
    print("NAMES OK" if good else "NAMES WRONG: compare by hand")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
