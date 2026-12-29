# test_session_tokens.py -- every rule of the session token counter, on transcripts
# made up here. No real transcript is looked for or opened.
# Run: python -B test_session_tokens.py -> SESSION TOKENS OK
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "session_tokens.py")
BAD = []


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def line(mid, total, kind="assistant"):
    return json.dumps({"type": kind, "message": {"id": mid, "usage": {
        "input_tokens": total, "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0, "output_tokens": 0}}}) + "\n"


def run(args, stdin="", env=None):
    e = dict(os.environ)
    e.pop("KINMERE_TMP", None)
    e.update(env or {})
    return subprocess.run([sys.executable, "-B", TOOL] + args, input=stdin,
                          capture_output=True, text=True, env=e)


def hook(path, session, state):
    return run(["--hook", "--state", state],
               json.dumps({"transcript_path": path, "session_id": session}))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        state = os.path.join(tmp, "state")
        path = os.path.join(tmp, "session.jsonl")

        # ids repeat over several lines: counted once, with the last usage.
        with open(path, "w") as f:
            f.write(line("a", 100))
            f.write(line("a", 100))
            f.write(line("a", 250))
            f.write(line("b", 50))
            f.write(line("c", 999999, kind="user"))
            f.write("not json\n")
            f.write(json.dumps({"type": "assistant", "message": {
                "id": "d", "usage": {"input_tokens": None}}}) + "\n")
            f.write('{"type": "assistant", "message": {"id": "e", "usage": {')
        r = run([path])
        check("FILE prints the total in millions, ids once with last usage",
              r.stdout.strip() == "0.00 million" and r.returncode == 0, r.stdout.strip())

        # 12 and 15 million, each said once; read in portions, half-written last line.
        with open(path, "w") as f:
            f.write(line("a", 13_000_000))
            f.write('{"type": "assistant", "message": {"id": "b", "usage": {"input_tok')
        r = hook(path, "s1", state)
        check("past 12 million is said", "12 million" in r.stdout and r.returncode == 0,
              r.stdout.strip())
        r = hook(path, "s1", state)
        check("12 million is said once only", r.stdout == "")
        with open(path, "a") as f:
            f.write('ens": 3000000, "output_tokens": 0}}}\n')
        r = hook(path, "s1", state)
        check("the half-written line counts when finished: past 15 million is said",
              "15 million" in r.stdout, r.stdout.strip())
        r = hook(path, "s1", state)
        check("15 million is said once only", r.stdout == "")

        # Both passed in one go: say only the 15.
        with open(path, "w") as f:
            f.write(line("a", 16_000_000))
        r = hook(path, "s2", state)
        check("both passed in one go: only the 15 is said",
              "15 million" in r.stdout and "12 million" not in r.stdout, r.stdout.strip())
        r = hook(path, "s2", state)
        check("and not again", r.stdout == "")

        # A shorter file starts again.
        with open(path, "w") as f:
            f.write(line("x", 10))
        r = hook(path, "s2", state)
        check("a shorter file starts again, quietly", r.stdout == "" and r.returncode == 0)
        r = run([path])
        check("the shorter file's total is its own", r.stdout.strip() == "0.00 million")

        # Missing file, bad stdin: exit 0, nothing on stdout.
        r = hook(os.path.join(tmp, "missing.jsonl"), "s3", state)
        check("a missing file: exit 0, nothing said", r.returncode == 0 and r.stdout == "")
        r = run(["--hook", "--state", state], "not json at all")
        check("bad stdin: exit 0, nothing said", r.returncode == 0 and r.stdout == "")
        r = run(["--hook"], "{}")
        check("stdin without the fields: exit 0, nothing said",
              r.returncode == 0 and r.stdout == "")

        # KINMERE_TMP is used when no --state is given.
        with open(path, "w") as f:
            f.write(line("a", 13_000_000))
        env = {"KINMERE_TMP": state}
        r = run(["--hook"], json.dumps({"transcript_path": path, "session_id": "s4"}), env)
        r2 = run(["--hook"], json.dumps({"transcript_path": path, "session_id": "s4"}), env)
        check("KINMERE_TMP holds the memory when --state is not given",
              "12 million" in r.stdout and r2.stdout == "")

        # Two calls at once must not spoil the memory file.
        with open(path, "w") as f:
            for i in range(200):
                f.write(line("m%d" % i, 1000))
        results = []
        threads = [threading.Thread(
            target=lambda: results.append(hook(path, "s5", state))) for _ in range(8)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        with open(os.path.join(state, "session_tokens.json")) as f:
            saved = json.load(f)
        check("two calls at once do not spoil the memory file",
              all(r.returncode == 0 for r in results)
              and sum(saved["s5"]["counted"].values()) == 200_000)

        # Nothing from the transcript is stored but numbers and the session id.
        with open(os.path.join(state, "session_tokens.json")) as f:
            text = f.read()
        check("the memory holds no transcript words or message ids",
              "input_tokens" not in text and '"m0"' not in text and "s5" in text)

    print("SESSION TOKENS FAILED", len(BAD)) if BAD else print("SESSION TOKENS OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
