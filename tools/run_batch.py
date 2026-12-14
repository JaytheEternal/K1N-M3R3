"""run_batch.py - batch runner for local-team jobs. Standard library only."""

import argparse
import os
import shlex
import shutil
import subprocess
import sys

ROOT = os.getcwd()
BOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "book.py")
RUNNER_PS1 = r"<DEV-ROOT>\Documents\coder-bench\prompts\run-job-priority.ps1"
STAMP_PY = r"<DEV-ROOT>\Documents\coder-bench\prompts\stamp.py"
REVIEW_CALL = r"<DEV-ROOT>\Documents\coder-bench\prompts\tools\review_call.py"

JOB_KEYS = dict(
    brief=("file", None),
    workdir=("file", None),
    test=("cmd", None),
    turns=("num", "30"),
    minutes=("num", "45"),
    note=("text", ""),
)
REQUIRED = ("brief", "workdir", "test")


class ParseError(Exception):
    def __init__(self, line, reason):
        Exception.__init__(self, reason)
        self.line = line
        self.reason = reason


def abs_path(path):
    return os.path.abspath(os.path.join(ROOT, path)).replace("/", "\\")


def parse(text):
    settings = dict(model=None, window=None, check=None)
    steps = []
    job = None
    started = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word = line.split(None, 1)[0]
        body = line[len(word):].strip()
        if word in ("JOB", "GATE", "COPY", "REVIEW"):
            job = None
            started = True
            parts = [p.strip() for p in body.split("|")]
            if word == "JOB":
                if not body:
                    raise ParseError(lineno, "JOB without label")
                job = dict(kind="JOB", line=lineno, label=body, keys=dict())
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
            if word not in JOB_KEYS:
                raise ParseError(lineno, "unknown word '%s' inside JOB %s" % (word, job["label"]))
            if word in job["keys"]:
                raise ParseError(lineno, "key '%s' twice in JOB %s" % (word, job["label"]))
            job["keys"][word] = body
            continue
        if word in ("model", "window", "check"):
            if started:
                raise ParseError(lineno, "%s must appear before the first step" % word)
            if settings[word] is not None:
                raise ParseError(lineno, "%s given twice" % word)
            settings[word] = body
        else:
            raise ParseError(lineno, "unknown word '%s'" % word)
    for step in steps:
        if step["kind"] == "JOB":
            for key in REQUIRED:
                if key not in step["keys"]:
                    raise ParseError(step["line"], "JOB %s missing required key %s" % (step["label"], key))
    if not steps:
        raise ParseError(len(text.splitlines()), "no JOB step")
    if settings["model"] is None:
        raise ParseError(0, "model required")
    if settings["window"] is None:
        settings["window"] = "KINMERE"
    return settings, steps


QUOTED = ("-TestCmd", "-CheckCmd", "-Note")


def build_job_args(job, settings, jn, njobs, args):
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
    if jn > 1 or (args.after_keep_loaded and jn == 1):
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


def plan_lines(settings, steps, args):
    lines = []
    jobs = [s for s in steps if s["kind"] == "JOB"]
    njobs = len(jobs)
    jn = 0
    for i, step in enumerate(steps, 1):
        kind = step["kind"]
        if kind == "JOB":
            jn += 1
            lines.append("STEP %d JOB %s | %s" % (i, step["label"],
                                                  join_args(build_job_args(step, settings, jn, njobs, args))))
        elif kind == "GATE":
            lines.append("STEP %d GATE %s | %s | wants %s" % (i, step["workdir"], step["command"], step["ok"]))
        elif kind == "COPY":
            lines.append("STEP %d COPY %s | %d files" % (i, step["dest"], len(step["files"])))
        else:
            lines.append("STEP %d REVIEW %s -> %s" % (i, step["prompt"], step["out"]))
    lines.append("PLAN %d steps, %d jobs, model %s" % (len(steps), njobs, settings["model"]))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a batch file of local-team jobs.")
    ap.add_argument("batchfile")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--after-keep-loaded", action="store_true")
    ap.add_argument("--keep-loaded-at-end", action="store_true")
    ap.add_argument("--runner")
    args = ap.parse_args(argv)
    with open(args.batchfile, encoding="utf-8") as fh:
        text = fh.read()
    try:
        settings, steps = parse(text)
    except ParseError as err:
        print("PARSE ERROR line %d: %s" % (err.line, err.reason))
        return 2
    if args.dry_run:
        for line in plan_lines(settings, steps, args):
            print(line)
        return 0
    return run(settings, steps, args)


def job_command(args, job_pairs):
    if args.runner:
        return [sys.executable, "-B", args.runner] + flatten(job_pairs)
    base = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", RUNNER_PS1]
    return base + flatten(job_pairs)


def do_step(step, settings, i, jn, njobs, args, state):
    kind = step["kind"]
    if kind == "JOB":
        pairs = build_job_args(step, settings, jn, njobs, args)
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
            return "exit %d" % n
        return None
    if kind == "GATE":
        cmd = shlex.split(step["command"])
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
    # REVIEW: never stops the batch
    prompt = step["prompt"]
    reason = None
    book_line = None
    try:
        if not os.path.isfile(os.path.join(ROOT, prompt)):
            reason = "missing prompt file"
        else:
            stamp = subprocess.run(["python", STAMP_PY], capture_output=True, text=True)
            if stamp.returncode != 0:
                reason = "stamp.py exit %d" % stamp.returncode
            else:
                book_line = "%s | %s | %s | ~+5 min | %s-review" % (
                    settings["window"], settings["model"], stamp.stdout.strip(), settings["window"])
                add = subprocess.run([sys.executable, "-B", BOOK, "add", book_line],
                                     capture_output=True, text=True)
                if add.returncode != 0:
                    reason = "book add exit %d" % add.returncode
                else:
                    rev = subprocess.run(["python", "-B", REVIEW_CALL, "--model", settings["model"],
                                          "--prompt-file", abs_path(prompt), "--max-tokens", "12000",
                                          "--timeout", "1800", "--out", abs_path(step["out"])],
                                         capture_output=True, text=True)
                    if rev.returncode != 0:
                        reason = "review_call exit %d" % rev.returncode
    except OSError as err:
        reason = "review failed to start: %s" % err
    finally:
        if book_line is not None:
            subprocess.run([sys.executable, "-B", BOOK, "del", book_line],
                           capture_output=True, text=True)
    if reason is not None:
        print("REVIEW FAILED step %d: %s" % (i, reason))
    return None


def run(settings, steps, args):
    if not os.environ.get("UNSLOTH_API_KEY"):
        print("BATCH STOP: UNSLOTH_API_KEY not set")
        return 4
    jobs = [s for s in steps if s["kind"] == "JOB"]
    njobs = len(jobs)
    state = dict(loaded=False)
    jn = 0
    for i, step in enumerate(steps, 1):
        if step["kind"] == "JOB":
            jn += 1
        reason = do_step(step, settings, i, jn, njobs, args, state)
        if reason is not None:
            print("BATCH STOP at step %d: %s" % (i, reason))
            if state["loaded"]:
                print("MODEL STILL LOADED: unload %s" % settings["model"])
            return 3
    print("BATCH DONE %d steps" % len(steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
