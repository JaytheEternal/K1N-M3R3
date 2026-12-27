# study_page.py -- a study's page (bets, what Jay saw, the result) and the gate on its numbers.
# A run made with a study page keeps its numbers closed until Jay has watched the films and written down what was seen.
# Prints only whether something is written or missing, never a result.
#   python -B gpu/study_page.py PAGE        the state of a page
#   python -B gpu/study_page.py --template  the lines to paste into a new page
import datetime
import hashlib
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEMPLATE = """## Bets, before the run

| Who | Bet | Note |
|---|---|---|
| Jay | ? | |
| Claude | ? | |

## What Jay saw, before any measurement was opened

<!-- the date, then Jay's own words; write this after watching the films -->

## Result

<!-- write this after the numbers are opened -->
"""

_WHO = {"jay": "jay", "owner": "jay", "the owner": "jay", "claude": "claude", "claude-heron": "claude"}
_NOTES = r"what (jay|the owner) saw"
_RESULT = r"^(result|the numbers)"


def _filled(text):
    return text.replace("*", "").strip().strip("?-._ \t").lower() not in ("", "tbd", "todo", "pending")


def _lines(text):
    """(line, heading level) for every line; level 0 = no heading. A # inside a code block is no heading."""
    fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"(#{1,6})\s", line)
        yield line, len(m.group(1)) if m else 0


def bets(text):
    """dict(jay=..., claude=...): the second cell of each one's row in a bets part, None when not filled."""
    out = dict(jay=None, claude=None)
    inside = False
    for line, level in _lines(text):
        if level or re.match(r"\*\*[^*]+\*\*:?\s*$", line) or (line.startswith("**") and re.search(r"\bbets?\b", line, re.I)):
            inside = re.search(r"\bbets?\b", line, re.I) is not None
        elif inside and line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            who = _WHO.get(cells[0].replace("*", "").strip().lower())
            if who and out[who] is None and len(cells) > 1 and _filled(cells[1]):
                out[who] = cells[1]
    return out


def _section(text, pattern):
    """The body under the first heading that matches, up to the next heading of the same or a higher level."""
    level_of, body = 0, []
    for line, level in _lines(text):
        if level_of:
            if level and level <= level_of:
                break
            body.append(line)
        elif level and re.search(pattern, line.lstrip("#").replace("*", "").strip(), re.I):
            level_of = level
    found = re.sub(r"<!--.*?(-->|$)", "", "\n".join(body), flags=re.S).strip()
    if any(_filled(line) for line, level in _lines(found) if not level):
        return found
    return None


def film_notes(text):
    return _section(text, _NOTES)


def result(text):
    return _section(text, _RESULT)


def _read(path):
    """The page's text, None when it can't be read."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    except (OSError, UnicodeError):
        return None


def sha(path):
    """First 12 hex of the sha256 of the file, the same for Windows and Linux line ends."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()[:12]


def inside_repo(path):
    try:
        return os.path.commonpath([os.path.realpath(REPO), os.path.realpath(path)]) == os.path.realpath(REPO)
    except ValueError:   # another drive
        return False


def bets_of(path):
    return bets(_read(path) or "")


def problems_before(path):
    """What keeps a run with this study page from starting. Empty = fine."""
    text = _read(path)
    if text is None:
        return ["no study page that can be read at %s" % path]
    if not inside_repo(path):
        return ["the study page %s is outside the repo" % path]
    found = bets(text)
    return ["%s: %s's bet is missing (a row in a table under a heading with the word Bets)" % (path, who)
            for key, who in (("jay", "Jay"), ("claude", "Claude")) if found[key] is None]


def page_path(study):
    """The page of a run: stored relative to the repo root."""
    return os.path.join(REPO, str(study).replace("\\", "/"))


def numbers_open(run_paths):
    """Reasons the numbers of these runs ("folder/NAME") must stay closed. Empty = open them."""
    reasons = []
    for run_path in run_paths:
        name = os.path.basename(run_path)
        try:
            with open(run_path + ".json", encoding="utf-8-sig") as fh:
                doc = json.load(fh)
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            reasons.append("%s: %s.json can't be read" % (name, name))
            continue
        if not isinstance(doc, dict) or not doc.get("study"):
            continue
        study = doc["study"]
        text = _read(page_path(study))
        if text is None:
            reasons.append("%s: its study page %s is missing or can't be read" % (name, study))
            continue
        found = bets(text)
        at_start = doc.get("bets") if isinstance(doc.get("bets"), dict) else {}   # kept by bp_terrain when the run began
        for key, who in (("jay", "Jay"), ("claude", "Claude")):
            if found[key] is None:
                reasons.append("%s: write %s's bet in %s" % (name, who, study))
            elif at_start.get(key) is not None and at_start[key] != found[key]:   # None: started anyway, without it
                reasons.append("%s: %s's bet in %s changed since the run began" % (name, who, study))
        if doc.get("films") is not False and film_notes(text) is None:
            reasons.append('%s: Jay watches the films first, then write it under "What Jay saw" in %s' % (name, study))
    return reasons


def require_open(run_paths):
    reasons = numbers_open(run_paths)
    if not reasons:
        return
    print("THE NUMBERS STAY CLOSED")
    for reason in reasons:
        print(" ", reason)
    print('Write what is missing, or add --open-anyway "reason" (the reason is kept with the run).', flush=True)
    raise SystemExit(6)


def pop_open_anyway(argv):
    """Take "--open-anyway REASON" out of argv; the reason, or None when the switch is not there."""
    if "--open-anyway" not in argv:
        return None
    i = argv.index("--open-anyway")
    reason = argv[i + 1].strip() if i + 1 < len(argv) else ""
    if not reason or reason.startswith("--"):
        print('--open-anyway needs a reason: --open-anyway "why"', flush=True)
        raise SystemExit(2)
    del argv[i:i + 2]
    return reason


def note_opened(run_paths, reason):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    line = "%s, %s\n" % (now, " ".join(str(reason).split()))
    for run_path in run_paths:
        try:
            with open(run_path + "-opened.txt", "a", encoding="utf-8") as fh:
                fh.write(line)
        except OSError as e:
            print("could not note the opening of %s: %s" % (os.path.basename(run_path), type(e).__name__))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--template"]:
        print(TEMPLATE, end="")
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print("use: python -B gpu/study_page.py PAGE, or --template")
        return 2
    text = _read(argv[0])
    if text is None:
        print("no study page that can be read at", argv[0])
        return 1
    found = bets(text)
    state = [("Jay's bet", found["jay"]), ("Claude's bet", found["claude"]),
             ("what Jay saw", film_notes(text)), ("result", result(text))]
    for label, value in state:
        print("%s: %s" % (label, "missing" if value is None else "written"))
    return 1 if any(value is None for _, value in state) else 0


if __name__ == "__main__":
    sys.exit(main())
