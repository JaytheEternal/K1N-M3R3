"""slot_bench.py - Qwen4 parallel-slot measurement on a REAL job (Owner GO 12/12 ~7:50 AM via the DeadLeagueBot window).
The job = 6 focused spec-review questions (S1 x3, shared tools x3), all sent AT ONCE, for each slot setting.
Records per setting: wall time, tokens/s per request + combined, VRAM, evictions, context, finish reasons, starved
answers, errors. Answers are kept (they ARE the spec review). Books + releases its own GPU line; unloads at the end.
Run from the repo root with UNSLOTH_API_KEY in the PROCESS env only:  python -B proofwork/slot_bench.py --slots 1 2 4 6
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, r"<CODER-BENCH>\prompts\tools")
from review_call import extract_answer  # noqa: E402  (the proven answer cleaner)

BASE = "http://127.0.0.1:8888"
BOOK = r"<HANDOFFS>\GPU-BOOKING.md"
STAMP = r"<CODER-BENCH>\prompts\stamp.py"
LABEL = "kinmere-slotbench-1212"
MODEL_PATH = "unsloth/Qwen4-35B-A3B-GGUF"
VARIANT = "UD-IQ2_XXS"
CTX = 131072            # the qwen4-128k alias settings: room for 6 slots
KV = "q8_0"

RULES = ("Do NOT write code. List ONLY what is impossible, contradictory, ambiguous, or would make a check unable to "
         "pass on correct code (numbered, one line each, quote the words). AT MOST 5, most serious first. If there is "
         "nothing, reply exactly: SPEC OK\n\n")
QUESTIONS = {
    "s1-gpu": ("s1", "You are reviewing ONE part of a spec for a change to working GPU code (Python + WGSL); the current code "
               "is pasted below the spec. FOCUS ONLY ON SECTION B (the GPU change) and the 64-bit maths: do slope_sense and "
               "the new b_senses lines give EXACTLY the sense formula and every listed example, and do they leave "
               "brain_senses = 0 bit for bit unchanged? "),
    "s1-proof": ("s1", "You are reviewing ONE part of a spec; the current code is pasted below it. FOCUS ONLY ON SECTION E "
                 "(the proof anchors): can every check pass on correct code, and would each listed planted bug make at least "
                 "one check fail? Name any check that is impossible, under-specified for a test writer, or too weak. "),
    "s1-cpu": ("s1", "You are reviewing ONE part of a spec; the current code is pasted below it. FOCUS ONLY ON SECTIONS A, C "
               "and D (the world option, the CPU guard, flags and saves): anything that conflicts with the pasted code, "
               "breaks old saves, or makes a GPU world refuse to start? "),
    "t5": ("tools", "You are reviewing ONE part of a spec for small tools; the code they start from is pasted below it. "
           "FOCUS ONLY ON T5 (run-job-priority.ps1) and its PROOF cases: anything that would change today's run-job "
           "behaviour when the new options are unused, or a proof case that cannot pass on correct code? "),
    "t2": ("tools", "You are reviewing ONE part of a spec for small tools; the code they call is pasted below it. FOCUS "
           "ONLY ON T2 (brief_fix.py) and its PROOF: ordering problems between fixes, idempotence, line endings, or a "
           "proof case that cannot pass on correct code? "),
    "t1": ("tools", "You are reviewing ONE part of a spec for small tools; the code they call is pasted below it. FOCUS "
           "ONLY ON T1 (brief_make.py) and its PROOF: would the made brief pass brief_lint (pasted) on a normal task, "
           "and can every proof case pass on correct code? "),
}


def body_of(name):
    t = open(os.path.join("proofwork", "review-%s-prompt.txt" % name), encoding="utf-8").read()
    return t.split("\n\n", 1)[1]          # drop the old one-paragraph header


def call(method, path, key, data=None, timeout=60):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=None if data is None else json.dumps(data).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def read_book():
    raw = open(BOOK, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return bom, raw[3 if bom else 0:].decode("utf-8").split("\r\n")


def write_book(bom, lines):
    data = "\r\n".join(lines).encode("utf-8")
    open(BOOK, "wb").write((b"\xef\xbb\xbf" if bom else b"") + data)


def stamp():
    return subprocess.run([sys.executable, STAMP], capture_output=True, text=True).stdout.strip()


def one_request(key, model, name, prompt, max_tokens, out_dir):
    t0 = time.time()
    rec = {"q": name, "error": "", "finish": "", "prompt_tok": 0, "completion_tok": 0, "reasoning_tok": 0,
           "answer_chars": 0}
    try:
        resp = call("POST", "/v1/chat/completions", key,
                    {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens},
                    timeout=5400)
        ch = resp["choices"][0]
        ans = extract_answer(ch["message"])
        u = resp.get("usage") or {}
        rec.update(finish=ch.get("finish_reason") or "", prompt_tok=u.get("prompt_tokens", 0),
                   completion_tok=u.get("completion_tokens", 0),
                   reasoning_tok=(u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                   answer_chars=len(ans))
        open(os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8").write(ans + "\n")
    except Exception as e:                # record, never hide
        rec["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
    rec["t0"] = t0
    rec["secs"] = round(time.time() - t0, 1)
    return rec


def run_setting(key, n, prompts, max_tokens, root):
    out_dir = os.path.join(root, "slots%d" % n)
    os.makedirs(out_dir, exist_ok=True)
    t_load = time.time()
    lr = call("POST", "/api/inference/load", key,
              {"model_path": MODEL_PATH, "gguf_variant": VARIANT, "max_seq_length": CTX, "cache_type_kv": KV,
               "n_parallel": n, "force_reload": True}, timeout=1800)
    while True:
        st = call("GET", "/api/inference/status", key)
        if st.get("model_identifier") and not st.get("loading") and not st.get("load_in_flight"):
            break
        if time.time() - t_load > 1800:
            raise RuntimeError("load did not finish in 30 min")
        time.sleep(5)
    info = {k: st.get(k) for k in ("model_identifier", "requested_parallel_slots", "parallel_slots", "context_length",
                                   "context_length_fitted", "effective_cache_type_kv", "resident_mib",
                                   "gpu_weights_mib", "host_weights_mib", "offloaded_layers", "offload_total_layers",
                                   "memory_warning")}
    info["load_secs"] = round(time.time() - t_load, 1)
    info["evicted"] = lr.get("evicted_slots") if isinstance(lr, dict) else None
    samples, stop = [], threading.Event()

    def sampler():
        while not stop.is_set():
            try:
                samples.append(call("GET", "/api/system/live", key, timeout=20))
            except Exception as e:
                samples.append({"error": str(e)[:100]})
            stop.wait(15)
    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=len(prompts)) as ex:       # ALL requests at once; the server queues by slot
        recs = list(ex.map(lambda kv: one_request(key, info["model_identifier"], kv[0], kv[1], max_tokens, out_dir),
                           prompts.items()))
    wall = round(time.time() - t0, 1)
    stop.set()
    th.join(timeout=30)
    for r in recs:
        r["start_offset"] = round(r.pop("t0") - t0, 1)
        r["tok_per_s"] = round(r["completion_tok"] / r["secs"], 2) if r["secs"] else 0
        r["starved"] = bool(r["answer_chars"] == 0 and not r["error"])
    total_tok = sum(r["completion_tok"] for r in recs)
    res = {"slots_asked": n, "wall_secs": wall, "combined_tok_per_s": round(total_tok / wall, 2) if wall else 0,
           "total_completion_tok": total_tok, "load": info, "requests": recs, "live_samples": samples}
    json.dump(res, open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8"), indent=1)
    print("SLOTS %d (got %s): wall %.0f s, combined %.1f tok/s, errors %d, starved %d, finish %s" % (
        n, info["parallel_slots"], wall, res["combined_tok_per_s"], sum(1 for r in recs if r["error"]),
        sum(1 for r in recs if r["starved"]), sorted(set(r["finish"] for r in recs))), flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slots", type=int, nargs="+", default=[1, 2, 4, 6])
    ap.add_argument("--max-tokens", type=int, default=32000)
    ap.add_argument("--out", default=os.path.join("proofwork", "slotbench"))
    a = ap.parse_args()
    key = os.environ.get("UNSLOTH_API_KEY")
    if not key:
        print("UNSLOTH_API_KEY not set (process env)")
        return 2
    bodies = {"s1": body_of("s1"), "tools": body_of("tools")}
    prompts = {q: head + RULES + bodies[src] for q, (src, head) in QUESTIONS.items()}
    bom, lines = read_book()
    busy = [ln for ln in lines[1:] if " | " in ln and not ln.startswith("#") and "IDLE since" not in ln
            and "idle until" not in ln.lower()]
    if busy:
        print("BUSY: " + " / ".join(busy))
        return 3
    st = call("GET", "/api/inference/status", key)
    if st.get("model_identifier"):
        print("BUSY model " + str(st.get("model_identifier")))
        return 3
    since = stamp()
    lines = [ln for ln in lines if ln != ""] + ["KINMERE | qwen4 128k slot bench %s | %s | ~+90 min | %s" % (
        "/".join(map(str, a.slots)), since, LABEL), ""]
    write_book(bom, lines)
    print("BOOK %s %s" % (since, LABEL), flush=True)
    os.makedirs(a.out, exist_ok=True)
    allres = []
    try:
        for n in a.slots:
            allres.append(run_setting(key, n, prompts, a.max_tokens, a.out))
    finally:
        try:
            st = call("GET", "/api/inference/status", key)
            if st.get("model_identifier"):
                call("POST", "/api/inference/unload", key, {"model_path": st["model_identifier"]}, timeout=120)
                print("UNLOAD " + st["model_identifier"])
        except Exception as e:
            print("UNLOAD failed: %s" % e)
        bom, lines = read_book()
        write_book(bom, [ln for ln in lines if not ln.endswith("| " + LABEL)])
        print("RELEASE %s %s" % (stamp(), LABEL), flush=True)
    json.dump([{k: v for k, v in r.items() if k != "live_samples"} for r in allres],
              open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8"), indent=1)
    print("SLOT BENCH DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
