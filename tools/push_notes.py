#!/usr/bin/env python3
# push_notes.py - notes for a push of main: release due, change list, tidy list.
# Called by git-hooks/pre-push. Always exits 0, never raises, changes nothing, offline, fast.
#   python -B tools/push_notes.py --release   release due, or why not
#   python -B tools/push_notes.py --tidy      list merged branches, worktrees, untracked files, leftovers
# Standard library only.

import datetime
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT_TIMEOUT = 5.0   # seconds per git call; normal calls take milliseconds
RELEASE_DAYS = 7
RELEASE_CHANGES = 10

SECTION_RE = re.compile(r"^## +(.+?) *$")
DATE_RE = re.compile(r"\((\d{1,2})/(\d{1,2})/(\d{4})\)")
VERSION_RE = re.compile(r"^v?(\d+(?:\.\d+)*)")
OPT_OUT_RE = re.compile(r"^\s*change-list:\s*none\s*$", re.I | re.M)


def _git(args, cwd):
    # (returncode, stdout), or None when git is missing, hangs or cannot start.
    try:
        proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=GIT_TIMEOUT)
        return proc.returncode, proc.stdout or ""
    except Exception:
        return None


def _ok(result):
    return result is not None and result[0] == 0


def _is_zero(sha):
    # git's all-zero id: a ref being created or deleted.
    return bool(sha) and set(sha) == {"0"}


# ---- release ----

def _sections(text):
    # [(heading, [lines])] for each "## " section, in file order.
    out = []
    for line in text.splitlines():
        m = SECTION_RE.match(line)
        if m:
            out.append((m.group(1), []))
        elif out:
            out[-1][1].append(line)
    return out


def _waiting(lines):
    # "- " lines at column 0 that wait for the release; lines under **Known problems are not counted.
    count = 0
    known = False
    for line in lines:
        if line.startswith("**"):
            known = line.startswith("**Known problems")
        elif line.startswith("- ") and not known:
            count += 1
    return count


def _version(heading):
    m = VERSION_RE.match(heading.strip())
    return m.group(1) if m else None


def _key(version):
    return tuple(int(x) for x in version.split("."))


def _release_parts(changelog_text, today):
    # (lines to print, due, reason when not due). Unreadable -> one RELEASE CHECK line, due False, no reason.
    def cannot(why):
        return ["RELEASE CHECK: %s, so the release timing is not checked." % why], False, None

    try:
        if not isinstance(changelog_text, str) or not changelog_text.strip():
            return cannot("CHANGELOG.md is missing or empty")
        sections = _sections(changelog_text.lstrip("\ufeff"))
        nxt = None
        last = None
        for heading, lines in sections:
            low = heading.lower()
            if nxt is None and ("next" in low or "not released" in low):
                nxt = (heading, lines)
            elif last is None and DATE_RE.search(heading):
                last = (heading, lines)
        if nxt is None:
            return cannot("CHANGELOG.md has no section named next or not released")
        if last is None:
            return cannot("CHANGELOG.md has no dated release (## VERSION (MM/DD/YYYY))")
        mo, dy, yr = DATE_RE.search(last[0]).groups()
        try:
            released = datetime.date(int(yr), int(mo), int(dy))
        except ValueError:
            return cannot("can't read the date %s/%s/%s in CHANGELOG.md" % (mo, dy, yr))
        if today is None:
            today = datetime.date.today()
        elif isinstance(today, datetime.datetime):
            today = today.date()
        days = (today - released).days
        if days < 0:
            return cannot("the release date %s/%s/%s is after today" % (mo, dy, yr))

        last_v = _version(last[0])
        next_v = _version(nxt[0])
        lines = []
        if last_v and next_v and _key(next_v) <= _key(last_v):
            lines.append("RELEASE CHECK: the next version %s is not above the last released one, %s."
                         % (next_v, last_v))

        n = _waiting(nxt[1])
        due = (days >= RELEASE_DAYS and n >= 1) or n >= RELEASE_CHANGES
        waits = "%d change%s wait%s" % (n, "" if n == 1 else "s", "s" if n == 1 else "")
        name = "last release %s" % last_v if last_v else "the last release"
        ago = "%d day%s ago" % (days, "" if days == 1 else "s")
        date_text = "%s/%s/%s" % (mo, dy, yr)
        if due:
            lines.append('RELEASE DUE: %s, %s was %s (%s). Ask Jay; the "next" part of CHANGELOG.md is the release text.'
                         % (waits, name, ago, date_text))
            return lines, True, None
        return lines, False, "No release due: %s, %s was %s (%s)." % (waits, name, ago, date_text)
    except Exception:
        return cannot("CHANGELOG.md can't be read")


def release_note(changelog_text, today, commits_since=None):
    # commits_since is accepted for the caller but not used: the count comes from the "next" section.
    try:
        lines, _due, _reason = _release_parts(changelog_text, today)
        return "\n".join(lines) or None
    except Exception:
        return "RELEASE CHECK: CHANGELOG.md can't be read, so the release timing is not checked."


def _read_changelog(root):
    try:
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as fh:
            return fh.read()
    except Exception:
        return None


# ---- change list ----

def _is_sim_code(path):
    # gpu/*.py and gpu/*.wgsl directly in gpu/, except tests, checks and reports.
    if not path.startswith("gpu/") or "/" in path[4:]:
        return False
    name = path[4:]
    return (name.endswith((".py", ".wgsl")) and not name.startswith(("test_", "check_"))
            and not name.endswith("_report.py"))


def change_list_note(changed_files, commit_messages):
    try:
        names = []
        for f in changed_files or []:
            p = str(f).replace("\\", "/")
            while p.startswith("./"):
                p = p[2:]
            if p not in names:
                names.append(p)
        if "CHANGELOG.md" in names:
            return None
        sim = [p for p in names if _is_sim_code(p) or p == "README.md"]
        if not sim:
            return None
        for m in commit_messages or []:
            if OPT_OUT_RE.search(str(m)):
                return None
        shown = ", ".join(sim[:5])
        if len(sim) > 5:
            shown += " and %d more" % (len(sim) - 5)
        return ('CHANGE LIST: %s changed but CHANGELOG.md did not. Add a plain-words line, '
                'or put "Change-list: none" in the commit message.' % shown)
    except Exception:
        return None


# ---- tidy ----

def _tidy_items(repo):
    # Dict of lists, or None when git is missing. Not a git folder -> all lists empty.
    items = {"branches": [], "worktrees": [], "untracked": [], "leftovers": []}
    if not os.path.isdir(repo):
        return items
    probe = _git(["rev-parse", "--is-inside-work-tree"], repo)
    if probe is None:
        return None
    if not _ok(probe):
        return items

    if _ok(_git(["rev-parse", "--verify", "-q", "refs/remotes/origin/main"], repo)):
        cur = _git(["symbolic-ref", "-q", "--short", "HEAD"], repo)
        current = "refs/heads/" + cur[1].strip() if _ok(cur) else None
        merged = _git(["for-each-ref", "--merged=refs/remotes/origin/main", "--format=%(refname)",
                       "refs/heads", "refs/remotes/origin"], repo)
        if _ok(merged):
            for ref in merged[1].splitlines():
                if ref in ("refs/heads/main", "refs/remotes/origin/main", "refs/remotes/origin/HEAD", current):
                    continue
                if ref.startswith("refs/heads/"):
                    items["branches"].append("local branch " + ref[len("refs/heads/"):])
                elif ref.startswith("refs/remotes/origin/"):
                    items["branches"].append("remote branch " + ref[len("refs/remotes/"):])

    wt = _git(["worktree", "list", "--porcelain"], repo)
    if _ok(wt):
        paths = [line[len("worktree "):] for line in wt[1].splitlines() if line.startswith("worktree ")]
        items["worktrees"] = paths[1:]   # the first one is the main folder

    # Read-only status: no index lock is taken. A slow repo times out and lists no untracked files.
    st = _git(["--no-optional-locks", "status", "--porcelain"], repo)
    untracked = []
    if _ok(st):
        for line in st[1].splitlines():
            if line.startswith("?? "):
                untracked.append(line[3:].strip().strip('"'))

    cands = ["runs/side-by-side", "PROJECTS/fast-look"]
    for pattern in ("PROJECTS/*-stop", ".kin-tmp/*"):
        for p in sorted(glob.glob(os.path.join(repo, *pattern.split("/")))):
            cands.append("/".join(os.path.relpath(p, repo).split(os.sep)))
    leftovers = []
    for c in dict.fromkeys(cands):
        if os.path.exists(os.path.join(repo, *c.split("/"))):
            leftovers.append(c)
    items["leftovers"] = leftovers
    items["untracked"] = [u for u in untracked if u.rstrip("/") not in leftovers]
    return items


def tidy_note(repo=None):
    try:
        items = _tidy_items(repo or ROOT)
        if items is None:
            return None
        parts = []
        for key, one, many in (("branches", "merged branch", "merged branches"),
                               ("worktrees", "extra worktree", "extra worktrees"),
                               ("untracked", "untracked file", "untracked files"),
                               ("leftovers", "leftover", "leftovers")):
            n = len(items[key])
            if n:
                parts.append("%d %s" % (n, one if n == 1 else many))
        if not parts:
            return None
        return ("TIDY: %s. Run python -B tools/push_notes.py --tidy to list them "
                "(listed only; look before deleting)." % ", ".join(parts))
    except Exception:
        return None


def tidy_list(repo=None):
    try:
        items = _tidy_items(repo or ROOT)
        if items is None:
            return ["TIDY: git not found, nothing listed."]
        lines = ["TIDY: listed only; look before deleting. Nothing was deleted."]
        sections = [("Merged into origin/main (not main, not the current branch):", items["branches"]),
                    ("Extra worktrees:", items["worktrees"]),
                    ("Untracked files (not ignored):", items["untracked"]),
                    ("Known leftovers:", items["leftovers"])]
        for title, rows in sections:
            lines.append(title)
            if rows:
                lines.extend("  " + r for r in rows)
            else:
                lines.append("  none")
        return lines
    except Exception:
        return ["TIDY: can't list the repo, nothing listed."]


# ---- pre-push ----

def _read_stdin():
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        return sys.stdin.read()
    except Exception:
        return ""


def _push_notes(stdin_text, root):
    # Notes for a push of refs/heads/main only; other branches print nothing.
    for line in stdin_text.splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[2] != "refs/heads/main":
            continue
        local_sha, remote_sha = parts[1], parts[3]
        if _is_zero(local_sha):
            return []   # deleting main: nothing to check
        if _is_zero(remote_sha):
            if not _ok(_git(["rev-parse", "--verify", "-q", "refs/remotes/origin/main"], root)):
                return []   # no origin/main to compare with
            base = "refs/remotes/origin/main"
        else:
            base = remote_sha
        rng = base + ".." + local_sha
        files_r = _git(["diff", "--name-only", rng], root)
        log_r = _git(["log", "--format=%B%x1e", rng], root)
        files = files_r[1].splitlines() if _ok(files_r) else []
        msgs = log_r[1].split("\x1e") if _ok(log_r) else []
        notes = [change_list_note(files, msgs), release_note(_read_changelog(root), None), tidy_note(root)]
        return [n for n in notes if n]
    return []


def main(argv=None, stdin_text=None, repo=None):
    # Always returns 0: a note that cannot be made must never block a push.
    try:
        args = list(sys.argv[1:] if argv is None else argv)
        root = repo or ROOT
        if "--tidy" in args:
            lines = tidy_list(root)
        elif "--release" in args:
            lines, _due, reason = _release_parts(_read_changelog(root), None)
            if reason:
                lines = lines + [reason]
        else:
            if stdin_text is None:
                stdin_text = _read_stdin()
            lines = _push_notes(stdin_text, root)
        for line in lines:
            print(line)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    main()
    sys.exit(0)
