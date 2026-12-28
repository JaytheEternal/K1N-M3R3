"""run_batch.py - batch runner for local-team jobs. Standard library only."""

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book as booklib  # shared booking-file helpers (foreign-line rule lives there)
import run_log  # the one place that logs local-model runs

# N1: ROOT is the folder the batch file lives in, or the nearest folder above it that holds
# an entry named '.git' (a file OR a folder). It is set from the batch file path in main(),
# never from the current folder.
ROOT = None
BOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "book.py")
# Shared workspace = the folder two levels above the repo (override: env KINMERE_WORKSPACE).
_WS = os.environ.get("KINMERE_WORKSPACE") or os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
_PROMPTS = os.path.join(_WS, "coder-bench", "prompts")
RUNNER_PS1 = os.path.join(_PROMPTS, "run-job-priority.ps1")
STAMP_PY = os.path.join(_PROMPTS, "stamp.py")
REVIEW_CALL = os.path.join(_PROMPTS, "tools", "review_call.py")

REVIEW_MIN_BYTES = 200
GPU_WAIT_MAX_MIN = 120
GPU_POLL_S = 30
REVIEW_STDERR_CAP = 40
NO_MODEL_KINDS = ("GATE", "COPY")   # every other kind of step, also a new one, must leave a row in the run log
JOB_REFUSED = (2, 3, 4, 5)          # run-job-priority.ps1 stopped before it asked the model
STUDIO_REFUSED = (2, 3, 4, 6)       # studio_job.py did
STATUS_URL = "http://127.0.0.1:8888/api/inference/status"
UNLOAD_URL = "http://127.0.0.1:8888/api/inference/unload"

JOB_KEYS = {
    "brief": ("file", None),
    "task": ("file", None),
    "review": ("file", None),
    "workdir": ("file", None),
    "test": ("cmd", None),
    "turns": ("num", "30"),
    "minutes": ("num", "45"),
    "note": ("text", ""),
    "review-note": ("text", ""),
    "review-prompt": ("file", None),
}
REQUIRED = ("brief", "workdir", "test", "task", "review")
STUDIO_KEYS = {
    "brief": ("file", None),
    "task": ("file", None),
    "review": ("file", None),
    "workdir": ("file", None),
    "outputs": ("filelist", ""),
    "files": ("filelist", ""),
    "web": ("bool", "no"),
    "tokens": ("num", "30000"),
    "minutes": ("num", "45"),
    "review-note": ("text", ""),
    "review-prompt": ("file", None),
}
STUDIO_REQUIRED = ("brief", "task", "review", "workdir", "outputs")


class ParseError(Exception):
    def __init__(self, line, reason):
        Exception.__init__(self, reason)
        self.line = line
        self.reason = reason


def abs_path(path):
    return os.path.abspath(os.path.join(ROOT, path)).replace("/", "\\")


def find_root(batchfile):
    """N1: batch file's own folder, else the nearest folder above it holding a '.git' entry."""
    here = os.path.dirname(os.path.abspath(batchfile))
    while True:
        if os.path.exists(os.path.join(here, ".git")):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


def inside_root(path):
    """True when the absolute path is ROOT itself or below it (N2)."""
    root = os.path.normcase(os.path.abspath(ROOT))
    target = os.path.normcase(os.path.abspath(path))
    if target == root:
        return True
    rel = os.path.relpath(target, root)
    return not (rel == ".." or rel.startswith(".." + os.sep))


def strip_outer_quotes(part):
    """X1/T13: drop one pair of matching outer quotes from a posix=False split part."""
    if len(part) >= 2 and part[0] == part[-1] and part[0] in ('"', "'"):
        return part[1:-1]
    return part


def pipe_list(value):
    """Split a '|' separated value into stripped, non-empty parts."""
    return [part.strip() for part in (value or "").split("|") if part.strip()]


def review_prompt_rel(job):
    """The review's prompt file: review path with its final '.txt' replaced by '-prompt.txt'."""
    given = job["keys"].get("review-prompt")
    if given:
        return given
    base = job["keys"]["review"]
    low = base.lower()
    if low.endswith(".txt"):
        return base[: len(base) - 4] + "-prompt.txt"
    return base + "-prompt.txt"


def read_text(path):
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()


def parse(text):
    settings = dict(model=None, window=None, check=None,
                    review_tokens=None, review_effort=None, review_timeout=None,
                    unload=None)
    steps = []
    job = None
    started = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word = line.split(None, 1)[0]
        body = line[len(word):].strip()
        if word in ("JOB", "STUDIO", "GATE", "COPY", "REVIEW"):
            job = None
            started = True
            parts = [p.strip() for p in body.split("|")]
            if word == "JOB":
                if not body:
                    raise ParseError(lineno, "JOB without label")
                job = dict(kind="JOB", line=lineno, label=body, keys=dict())
                steps.append(job)
            elif word == "STUDIO":
                if not body:
                    raise ParseError(lineno, "STUDIO without label")
                job = dict(kind="STUDIO", line=lineno, label=body, keys=dict())
                steps.append(job)
            elif word == "GATE":
                if len(parts) < 3:
                    raise ParseError(lineno, "GATE needs <ok text> | <workdir> | <command>")
                steps.append(dict(kind="GATE", line=lineno, ok=parts[0],
                                  workdir=parts[1], command="|".join(parts[2:]).strip()))
            elif word == "COPY":
                if len(parts) < 2:
                    raise ParseError(lineno, "COPY needs <dest dir> | <file>")
                steps.append(dict(kind="COPY", line=lineno, dest=parts[0], files=parts[1:]))
            else:
                if len(parts) < 2:
                    raise ParseError(lineno, "REVIEW needs <prompt file> | <out file>")
                steps.append(dict(kind="REVIEW", line=lineno, prompt=parts[0], out=parts[1]))
            continue
        if job is not None:
            kind = job["kind"]
            keys_map = JOB_KEYS if kind == "JOB" else STUDIO_KEYS
            if word not in keys_map:
                raise ParseError(lineno, "unknown word '%s' inside %s %s" % (word, kind, job["label"]))
            if word in job["keys"]:
                raise ParseError(lineno, "key '%s' twice in %s %s" % (word, kind, job["label"]))
            if word in ("turns", "minutes"):
                if not body.isdigit() or int(body) <= 0:
                    raise ParseError(lineno, "%s %s %s must be a positive integer" % (kind, job["label"], word))
            if word == "brief" and not body:
                raise ParseError(lineno, "%s %s brief is empty" % (kind, job["label"]))
            if kind == "STUDIO" and word == "tokens":
                if not body.isdigit() or not 1000 <= int(body) <= 60000:
                    raise ParseError(lineno, "STUDIO %s tokens must be an integer 1000..60000" % job["label"])
            if kind == "STUDIO" and word == "web":
                if body.lower() not in ("yes", "no"):
                    raise ParseError(lineno, "STUDIO %s web value '%s' must be yes or no" % (job["label"], body))
            job["keys"][word] = body
            continue
        if word in ("model", "window", "check", "review-tokens", "review-effort",
                    "review-timeout", "unload"):
            key = word.replace("-", "_")
            if settings[key] is not None:
                raise ParseError(lineno, "%s given twice" % word)
            if word == "unload":
                low = body.lower()
                if low in ("yes", "y", "true", "on", "1"):
                    settings["unload"] = True
                elif low in ("", "no", "n", "false", "off", "0"):
                    settings["unload"] = False
                else:
                    raise ParseError(lineno, "unload value '%s' must be yes or no" % body)
                continue
            if started:
                raise ParseError(lineno, "%s must appear before the first step" % word)
            settings[key] = body
        else:
            raise ParseError(lineno, "unknown word '%s'" % word)
    for step in steps:
        kind = step["kind"]
        if kind in ("JOB", "STUDIO"):
            needed = REQUIRED if kind == "JOB" else STUDIO_REQUIRED
            for key in needed:
                if key not in step["keys"]:
                    raise ParseError(step["line"], "%s %s missing required key %s" % (kind, step["label"], key))
    if not any(step["kind"] in ("JOB", "REVIEW", "STUDIO") for step in steps):
        raise ParseError(len(text.splitlines()), "no JOB or REVIEW step")
    if settings["model"] is None:
        raise ParseError(0, "model required")
    if settings["window"] is None:
        settings["window"] = "KINMERE"
    if settings["review_tokens"] is None:
        settings["review_tokens"] = 30000
    else:
        try:
            tokens = int(settings["review_tokens"])
        except ValueError:
            raise ParseError(0, "review-tokens must be an integer 1000..200000")
        if not 1000 <= tokens <= 200000:
            raise ParseError(0, "review-tokens must be an integer 1000..200000")
        settings["review_tokens"] = tokens
    if settings["review_effort"] is None:
        settings["review_effort"] = "medium"
    elif settings["review_effort"] not in ("low", "medium", "high"):
        raise ParseError(0, "review-effort must be low, medium or high")
    if settings["review_timeout"] is None:
        settings["review_timeout"] = 2400
    else:
        try:
            seconds = int(settings["review_timeout"])
        except ValueError:
            raise ParseError(0, "review-timeout must be an integer 60..14400")
        if not 60 <= seconds <= 14400:
            raise ParseError(0, "review-timeout must be an integer 60..14400")
        settings["review_timeout"] = seconds
    if settings["unload"] is None:
        settings["unload"] = False
    return settings, steps


QUOTED = ("-TestCmd", "-CheckCmd", "-Note")


def build_job_args(job, settings, jn, njobs, args, loaded=False):
    pairs = []
    keys = job["keys"]
    pairs.append(("-Window", settings["window"]))
    pairs.append(("-PromptFile", abs_path(keys["brief"])))
    pairs.append(("-WorkDir", abs_path(keys["workdir"])))
    pairs.append(("-Label", job["label"]))
    pairs.append(("-Model", settings["model"]))
    pairs.append(("-MaxTurns", keys.get("turns", "30")))
    pairs.append(("-TestCmd", keys["test"]))
    pairs.append(("-StallMinutes", "14"))
    pairs.append(("-MaxMinutes", keys.get("minutes", "45")))
    if jn < njobs or (args.keep_loaded_at_end and jn == njobs):
        pairs.append(("-KeepLoaded", None))
    # loaded: this batch's own earlier step (e.g. a REVIEW) left the model loaded - not a foreign busy model
    if jn > 1 or (args.after_keep_loaded and jn == 1) or loaded:
        pairs.append(("-AfterKeepLoaded", None))
    if jn == njobs and settings["check"] is not None:
        pairs.append(("-CheckCmd", settings["check"]))
    pairs.append(("-Note", keys.get("note", "")))
    return pairs


def join_args(pairs):
    parts = []
    for flag, value in pairs:
        if value is None:
            parts.append(flag)
        elif flag in QUOTED:
            parts.append('%s "%s"' % (flag, value))
        else:
            parts.append("%s %s" % (flag, value))
    return " ".join(parts)


def flatten(pairs):
    out = []
    for flag, value in pairs:
        out.append(flag)
        if value is not None:
            out.append(value)
    return out


def path_problem(line, key, raw, want_dir):
    """N2: one problem line, or None when the resolved path is fine.

    want_dir: True = must be an existing folder, False = must be an existing file,
    None = a new folder is allowed, only the ROOT rule applies (COPY dest).
    """
    if not inside_root(abs_path(raw)):
        return "PATH ERROR line %d: %s %s outside ROOT" % (line, key, abs_path(raw))
    target = abs_path(raw)
    if want_dir is True:
        bad = not os.path.isdir(target)
    elif want_dir is False:
        bad = not os.path.isfile(target)
    else:
        bad = False
    if bad:
        return "PATH ERROR line %d: %s %s not found" % (line, key, target)
    return None


def path_problems(steps):
    """N2 (T9): every bad path in the batch, not just the first."""
    found = []
    for step in steps:
        kind = step["kind"]
        line = step["line"]
        if kind == "JOB":
            keys = step["keys"]
            for key in ("brief", "task", "workdir"):
                problem = path_problem(line, key, keys[key], key == "workdir")
                if problem:
                    found.append(problem)
        elif kind == "STUDIO":
            keys = step["keys"]
            for key in ("brief", "task", "workdir"):
                problem = path_problem(line, key, keys[key], key == "workdir")
                if problem:
                    found.append(problem)
            for src in pipe_list(keys.get("files", "")):
                problem = path_problem(line, "file", src, False)
                if problem:
                    found.append(problem)
        elif kind == "GATE":
            problem = path_problem(line, "workdir", step["workdir"], True)
            if problem:
                found.append(problem)
        elif kind == "COPY":
            for src in step["files"]:
                problem = path_problem(line, "src", src, False)
                if problem:
                    found.append(problem)
            problem = path_problem(line, "dest", step["dest"], None)
            if problem:
                found.append(problem)
        else:
            problem = path_problem(line, "prompt", step["prompt"], False)
            if problem:
                found.append(problem)
    return found


def review_guard(steps):
    """N3 (T20): the review must exist, be a real answer, and cover this task."""
    review_outs = set()
    for step in steps:
        if step["kind"] == "REVIEW":
            review_outs.add(os.path.normcase(abs_path(step["out"])))
    found = []
    for step in steps:
        if step["kind"] not in ("JOB", "STUDIO"):
            continue
        line = step["line"]
        label = step["label"]
        kind = step["kind"]
        keys = step["keys"]
        review_abs = abs_path(keys["review"])
        why = []
        if not os.path.isfile(review_abs):
            why.append("review file missing: %s" % review_abs)
        else:
            try:
                text = read_text(review_abs)
            except Exception as err:
                why.append("review file unreadable: %s: %s" % (type(err).__name__, err))
            else:
                if len(text.encode("utf-8")) < REVIEW_MIN_BYTES and not any(w in text for w in ("SPEC OK", "CODE OK", "TASKS OK")) and not text.lstrip().startswith("1."):
                    why.append("review file too small: %d bytes" % len(text.encode("utf-8")))
                elif "EMPTY ANSWER" in text:
                    why.append("review says EMPTY ANSWER")
        if os.path.normcase(review_abs) in review_outs:
            why.append("review runs in this batch; run the review batch first, "
                       "read it, then launch the code batch")
        prompt_rel = review_prompt_rel(step)
        prompt_abs = abs_path(prompt_rel)
        task_abs = abs_path(keys["task"])
        if not os.path.isfile(prompt_abs):
            why.append("review prompt file missing: %s" % prompt_abs)
        elif not os.path.isfile(task_abs):
            why.append("task file missing: %s" % task_abs)
        else:
            try:
                prompt = read_text(prompt_abs)
            except Exception as err:
                why.append("review prompt unreadable: %s: %s" % (type(err).__name__, err))
            else:
                name = os.path.basename(keys["task"]).lower()
                if name not in prompt.lower():
                    why.append("review prompt does not mention the task file %s" % keys["task"])
        for reason in why:
            found.append("REVIEW GUARD line %d %s %s: %s" % (line, kind, label, reason))
    return found


def plan_lines(settings, steps, args):
    lines = []
    jobs = [s for s in steps if s["kind"] == "JOB"]
    njobs = len(jobs)
    jn = 0
    reviewed = False
    for i, step in enumerate(steps, 1):
        kind = step["kind"]
        if kind == "REVIEW":
            reviewed = True
        if kind == "JOB":
            jn += 1
            plan = "STEP %d JOB %s | %s" % (i, step["label"],
                                            join_args(build_job_args(step, settings, jn, njobs, args,
                                                                     loaded=reviewed)))
            note = step["keys"].get("review-note")
            if note:
                plan += " | review-note %s" % note
            lines.append(plan)
        elif kind == "STUDIO":
            keys = step["keys"]
            lines.append("STEP %d STUDIO %s | %d files -> %s | web %s" % (
                i, step["label"], len(pipe_list(keys.get("files", ""))),
                ",".join(pipe_list(keys.get("outputs", ""))), keys.get("web", "no").lower()))
        elif kind == "GATE":
            lines.append("STEP %d GATE %s | %s | wants %s" % (i, step["workdir"], step["command"], step["ok"]))
        elif kind == "COPY":
            lines.append("STEP %d COPY %s | %d files" % (i, step["dest"], len(step["files"])))
        else:
            lines.append("STEP %d REVIEW %s -> %s" % (i, step["prompt"], step["out"]))
            lines.append("REVIEW SETTINGS tokens %d effort %s timeout %d" % (
                settings["review_tokens"], settings["review_effort"], settings["review_timeout"]))
    lines.append("PLAN %d steps, %d jobs, model %s" % (len(steps), njobs, settings["model"]))
    return lines


def unload_model(model):
    """V3/T5: ask the Studio to unload <model>; returns (ok, model_identifier or reason)."""
    try:
        key = os.environ.get("UNSLOTH_API_KEY")
        headers = dict(Authorization="Bearer " + str(key))
        with urllib.request.urlopen(urllib.request.Request(STATUS_URL, headers=headers),
                                    timeout=10) as resp:
            reply = json.loads(resp.read().decode("utf-8", errors="replace"))
        if not isinstance(reply, dict):
            return False, "status reply is not JSON object"
        identifier = reply.get("model_identifier")
        if not identifier:
            return True, "nothing loaded"
        body = json.dumps(dict(model_path=identifier)).encode("utf-8")
        headers["Content-Type"] = "application/json"
        with urllib.request.urlopen(
                urllib.request.Request(UNLOAD_URL, data=body, headers=headers),
                timeout=60) as resp:
            resp.read()
        return True, identifier
    except Exception as err:
        return False, "%s: %s" % (type(err).__name__, err)


def main(argv=None):
    global ROOT
    ap = argparse.ArgumentParser(description="Run a batch file of local-team jobs.")
    ap.add_argument("batchfile")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--after-keep-loaded", action="store_true")
    ap.add_argument("--keep-loaded-at-end", action="store_true")
    ap.add_argument("--runner")
    args = ap.parse_args(argv)
    try:
        root = find_root(args.batchfile)
    except OSError as err:
        print("PARSE ERROR line 0: %s: %s" % (type(err).__name__, err))
        return 2
    if root is None:
        print("PARSE ERROR line 0: batch file is not inside a git checkout")
        return 2
    ROOT = root
    print("ROOT " + ROOT)
    try:
        with open(args.batchfile, encoding="utf-8-sig") as fh:
            text = fh.read()
    except Exception as err:
        print("PARSE ERROR line 0: batch file unreadable: %s: %s" % (type(err).__name__, err))
        return 2
    try:
        settings, steps = parse(text)
    except ParseError as err:
        print("PARSE ERROR line %d: %s" % (err.line, err.reason))
        return 2
    problems = path_problems(steps)
    for problem in problems:
        print(problem)
    if problems:
        return 2
    guard = review_guard(steps)
    for problem in guard:
        print(problem)
    if guard:
        return 6
    if args.dry_run:
        for line in plan_lines(settings, steps, args):
            print(line)
        return 0
    return run(settings, steps, args)


def job_command(args, job_pairs):
    if args.runner:
        if args.runner.lower().endswith(".py"):
            return [sys.executable, "-B", args.runner] + flatten(job_pairs)
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                args.runner] + flatten(job_pairs)
    base = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", RUNNER_PS1]
    return base + flatten(job_pairs)


def do_step(step, settings, i, jn, njobs, args, state):
    kind = step["kind"]
    if kind == "JOB":
        pairs = build_job_args(step, settings, jn, njobs, args, loaded=state["loaded"])
        if ("-KeepLoaded", None) in pairs:
            state["loaded"] = True
        proc = subprocess.Popen(job_command(args, pairs), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        last = ""
        for out_line in proc.stdout:
            sys.stdout.write(out_line)
            last = out_line
        sys.stdout.flush()
        proc.wait()
        marker = "JOB %s DONE exit " % step["label"]
        if not last.strip().startswith(marker):
            return "no JOB done line for %s" % step["label"]
        code = last.strip()[len(marker):].strip()
        try:
            n = int(code)
        except ValueError:
            return "bad exit code on done line for %s" % step["label"]
        if n != 0:
            state["asked"] = n not in JOB_REFUSED
            return "exit %d" % n
        return None
    if kind == "STUDIO":
        script = os.environ.get("KINMERE_STUDIO_JOB") or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "studio_job.py")
        if not os.path.isfile(script):
            state["asked"] = False
            return "studio script missing: %s" % script
        keys = step["keys"]
        cmd = [sys.executable, "-B", script,
               "--model", settings["model"],
               "--label", step["label"],
               "--prompt-file", abs_path(keys["brief"]),
               "--workdir", abs_path(keys["workdir"]),
               "--files", "|".join(abs_path(f) for f in pipe_list(keys.get("files", ""))),
               "--outputs", "|".join(pipe_list(keys.get("outputs", ""))),
               "--web", keys.get("web", "no").lower(),
               "--tokens", keys.get("tokens", "30000"),
               "--minutes", keys.get("minutes", "45"),
               "--lessons", os.path.join(ROOT, "PROJECTS", "team-lessons", "lessons.md"),
               "--proposed", os.path.join(ROOT, "PROJECTS", "team-lessons", "proposed")]
        if state["loaded"]:
            cmd.append("--own-model")
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        for out_line in proc.stdout:
            sys.stdout.write(out_line)
        sys.stdout.flush()
        code = proc.wait()
        if code in (0, 1, 5):
            state["loaded"] = True
        if code != 0:
            state["asked"] = code not in STUDIO_REFUSED
            return "studio exit %d" % code
        return None
    if kind == "GATE":
        cmd = [strip_outer_quotes(part) for part in shlex.split(step["command"], posix=False)]
        try:
            proc = subprocess.run(cmd, cwd=os.path.join(ROOT, step["workdir"]),
                                  capture_output=True, text=True, errors="replace")
        except OSError as err:
            return "gate command failed to start: %s" % err
        out = (proc.stdout or "") + (proc.stderr or "")
        if step["ok"] not in out:
            return "gate output lacks %s" % step["ok"]
        return None
    if kind == "COPY":
        dest = os.path.join(ROOT, step["dest"])
        try:
            os.makedirs(dest, exist_ok=True)
            for f in step["files"]:
                src = os.path.join(ROOT, f)
                if not os.path.isfile(src):
                    return "missing file %s" % f
                shutil.copy2(src, dest)
        except OSError as err:
            return "copy failed: %s" % err
        return None
    # REVIEW: never stops the batch (T11: its own failures are counted, not a stop)
    prompt = step["prompt"]
    out = step["out"]
    reason = None
    try:
        if not os.path.isfile(os.path.join(ROOT, prompt)):
            reason = "missing prompt file"
            state["asked"] = False
        else:
            rev = subprocess.run(["python", "-B", REVIEW_CALL, "--model", settings["model"],
                                  "--prompt-file", abs_path(prompt),
                                  "--max-tokens", str(settings["review_tokens"]),
                                  "--reasoning-effort", settings["review_effort"],
                                  "--timeout", str(settings["review_timeout"]),
                                  "--out", abs_path(out)],
                                 capture_output=True, text=True, errors="replace")
            print_review_stderr(rev.stderr)
            if rev.returncode != 0:
                state["asked"] = rev.returncode != 2   # 2 = no key or bad arguments
                reason = "review_call exit %d" % rev.returncode
            else:
                target = abs_path(out)
                if not os.path.isfile(target) or os.path.getsize(target) == 0:
                    reason = "out file missing or empty"
                else:
                    reason = None
                    print("REVIEW OK %s %d bytes" % (out, os.path.getsize(target)))
                    state["loaded"] = True
    except Exception as err:
        reason = "%s: %s" % (type(err).__name__, err)
    if reason is not None:
        print("REVIEW %s FAILED: %s" % (out, reason))
        state["review_failures"] += 1
        state["failed"] = reason   # a failed review does not stop the batch, but the run log must say it
    return None


def print_review_stderr(text, cap=REVIEW_STDERR_CAP):
    """N5: every stderr line prefixed, capped at <cap> lines."""
    lines = (text or "").splitlines()
    for line in lines[:cap]:
        print("REVIEW stderr: " + line)
    if len(lines) > cap:
        print("REVIEW stderr: ... %d more lines" % (len(lines) - cap))


def run(settings, steps, args):
    if not os.environ.get("UNSLOTH_API_KEY"):
        print("BATCH STOP: UNSLOTH_API_KEY not set")
        if args.after_keep_loaded:
            print("MODEL STILL LOADED: unload %s" % settings["model"])
        return 4
    jobs = [s for s in steps if s["kind"] == "JOB"]
    njobs = len(jobs)
    state = dict(loaded=args.after_keep_loaded, review_failures=0)
    uses_gpu = any(s["kind"] in ("JOB", "REVIEW", "STUDIO") for s in steps)
    hold = None
    if uses_gpu:
        hold = hold_booking(settings, steps)
        if hold is None:
            return stop_batch(3, settings, state)
    try:
        code = run_steps(settings, steps, args, state, njobs, hold)
    finally:
        release_booking(hold)
    if code is not None:
        return code
    if settings["unload"] and state["loaded"]:
        ok, info = unload_model(settings["model"])
        if ok:
            print("UNLOADED %s" % info)
        else:
            print("UNLOAD FAILED: %s" % info)
            print("MODEL STILL LOADED: unload %s" % settings["model"])
    elif state["loaded"]:
        print("MODEL STILL LOADED: unload %s" % settings["model"])
    print("BATCH DONE %d steps, %d review failures" % (len(steps), state["review_failures"]))
    return 7 if state["review_failures"] else 0


def check_logged(step, settings, state, before, began, reason):
    """Every step that asked the model must have left a row; if its tool forgot, write a plain one here."""
    if step["kind"] in NO_MODEL_KINDS or not state["asked"]:
        return
    label = step.get("label") or os.path.basename(step.get("prompt") or "") or step["kind"]
    try:
        if run_log.has_row(label, before):
            return
    except Exception as err:   # a log that cannot be read must not stop the batch; the write below says what is wrong
        print("RUN LOG CHECK FAILED: %s: %s" % (type(err).__name__, err))
    run_log.add_row_safe(label, step["kind"].lower(), settings["model"], "" if reason is None else "stopped",
                         time.monotonic() - began,
                         "row by run_batch: the tool left none" + ("" if reason is None else "; " + reason))


def run_steps(settings, steps, args, state, njobs, hold):
    """The step loop. Returns an exit code on a stop, None when every step ran."""
    jn = 0
    for i, step in enumerate(steps, 1):
        if step["kind"] == "JOB":
            jn += 1
        if hold is not None and step["kind"] in ("JOB", "REVIEW", "STUDIO"):
            reassert_booking(hold)
        state["failed"] = None
        state["asked"] = True   # do_step says so when a step ended before it asked the model
        before, began = run_log.sizes(), time.monotonic()
        try:
            reason = do_step(step, settings, i, jn, njobs, args, state)
        except Exception as err:
            check_logged(step, settings, state, before, began, type(err).__name__)
            print("BATCH STOP: step %d %s %s: %s" % (i, step["kind"], type(err).__name__, err))
            return stop_batch(3, settings, state)
        check_logged(step, settings, state, before, began, reason or state["failed"])
        if reason is not None:
            print("BATCH STOP at step %d: %s" % (i, reason))
            return stop_batch(3, settings, state)
    return None


def batch_stamp():
    """since-stamp for our booking line: stamp.py, or the same 'M/D h:mm AM' shape locally."""
    try:
        r = subprocess.run(["python", STAMP_PY], capture_output=True, text=True, errors="replace")
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return booklib.stamp()


def hold_booking(settings, steps):
    """ONE booking line for the whole batch: wait while OTHER windows hold the GPU, then book once.
    Returns the held line, or None (BATCH STOP printed) when it could not be booked."""
    window = settings["window"]
    ok = booklib.wait_foreign(window, GPU_WAIT_MAX_MIN, GPU_POLL_S, out=lambda m: print(m, flush=True))
    if not ok:
        print("BATCH STOP: GPU still booked by another window after %d min" % GPU_WAIT_MAX_MIN)
        return None
    minutes = 0
    for s in steps:
        if s["kind"] in ("JOB", "STUDIO"):
            minutes += int(s["keys"].get("minutes", "45")) + 5
        elif s["kind"] == "REVIEW":
            minutes += settings["review_timeout"] // 60
    line = "%s | %s | %s | ~+%d min | %s-batch" % (window, settings["model"], batch_stamp(),
                                                   max(minutes, 1), window)
    try:
        booklib.add(line)
    except Exception as err:
        print("BATCH STOP: book add failed: %s: %s" % (type(err).__name__, err))
        return None
    print("BOOK " + line, flush=True)
    return line


def reassert_booking(line):
    """The job wrapper replaces/removes every line of our window when it books and releases; put the
    batch line back (idempotent) so the GPU never looks free between steps."""
    try:
        booklib.ensure(line)
    except Exception as err:
        print("BOOK re-assert FAILED: %s: %s" % (type(err).__name__, err))


def release_booking(line):
    """Release exactly once, at the very end (also after failure or exception)."""
    if line is None:
        return
    try:
        booklib.delete(line)
        print("RELEASE " + line)
        print("GPU released")
    except Exception as err:
        print("REVIEW booking delete FAILED: %s: %s" % (type(err).__name__, err))


def stop_batch(code, settings, state):
    """X2/T17: the MODEL STILL LOADED line, if the rule says so, then the exit code."""
    if state["loaded"]:
        print("MODEL STILL LOADED: unload %s" % settings["model"])
    return code


if __name__ == "__main__":
    sys.exit(main())
