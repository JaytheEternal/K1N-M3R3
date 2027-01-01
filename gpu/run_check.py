# run_check.py -- after a run: are all its files there and whole, and is the study written up?
# Looks at files, days and the invalid marks only. Never prints population numbers, gene values or any result.
#   python -B gpu/run_check.py FOLDER/NAME [--no-film] [--closeups 1,8]
#   python -B gpu/run_check.py --unfiled     runs whose study page has no result yet
import argparse
import csv
import json
import os
import sys
import zipfile

import kin_tmp
import study_page

REPO = study_page.REPO
BIG_JSON = 200000   # unfiled() skips larger files: a run's NAME.json is small


def _doc(path):
    with open(path, encoding="utf-8-sig") as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict):
        raise ValueError("not a run's json")
    return doc


def _table(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _temp():
    """The temp folder of kin-tmp.local.txt or KINMERE_TMP, None when there is none."""
    try:
        path = kin_tmp.base_dir()
        return os.path.abspath(path) if path else None
    except (OSError, RuntimeError):
        return None


def _same(path):
    return os.path.normcase(os.path.realpath(path))


def homes(repo_root):
    """Where runs may live: runs/, and for this checkout also the big-data folder, the one that holds the temp folder."""
    found = [os.path.join(repo_root, "runs")]
    temp = _temp() if os.path.realpath(repo_root) == os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")) else None
    data = temp and os.path.dirname(temp)
    if data and os.path.dirname(data) != data:   # never a whole drive
        found.append(data)
    return found


def _inside(path, folder):
    path, folder = (os.path.normcase(os.path.realpath(p)) for p in (path, folder))
    try:
        return os.path.commonpath([folder, path]) == folder
    except ValueError:   # another drive
        return False


def _inside_runs(out):
    runs, *data = homes(REPO)
    return _inside(out, runs) or any(_inside(out, d) for d in data) and not _inside(out, _temp())


def _file(out, fname, problems):
    """True when the file is there, not empty and, for an .npz, a whole zip."""
    path = os.path.join(out, fname)
    try:
        if not os.path.isfile(path):
            problems.append("missing: " + fname)
        elif os.path.getsize(path) == 0:
            problems.append("empty: " + fname)
        else:
            if fname.endswith(".npz"):
                with zipfile.ZipFile(path) as z:
                    bad = z.testzip()
                if bad is not None:
                    problems.append("damaged: %s (%s)" % (fname, bad))
                    return False
            return True
    except Exception as e:
        problems.append("can't be opened: %s (%s)" % (fname, type(e).__name__))
    return False


def _check(out, name, films, closeups, problems):
    if not _inside_runs(out):
        problems.append("results are outside runs/ and the big-data folder")
    if not _file(out, name + ".json", problems):
        return
    try:
        doc = _doc(os.path.join(out, name + ".json"))
        days = int(doc["days"])
    except Exception:
        problems.append("can't be read: %s.json" % name)
        return
    if doc.get("invalid") != 0:
        problems.append("%s.json says the run is invalid" % name)
    films = films and doc.get("films") is not False
    extended = name.endswith("-x")
    start_day = doc.get("start_day")   # spec CLOUDS B1: a run that went on from another one under its own name
    base = name[:-2] if extended else name
    genes, bonds = "gene_seed" in doc, bool(doc.get("bonds"))
    if extended:   # an extension's json names no gene seed: the run it goes on from does
        try:
            first = base   # the genes are named in the very first run only
            while first.endswith("-x") and "gene_seed" not in _doc(os.path.join(out, first + ".json")):
                first = first[:-2]
            genes = genes or "gene_seed" in _doc(os.path.join(out, first + ".json"))
        except Exception:
            problems.append("can't be read: %s.json, the run this one goes on from" % base)

    if _file(out, name + ".csv", problems):
        try:
            rows = _table(os.path.join(out, name + ".csv"))
            if not rows:
                problems.append("no rows: %s.csv" % name)
            elif any(str(row.get("invalid")).strip() != "0" for row in rows):
                problems.append("%s.csv: the invalid column is not all 0" % name)
        except Exception:
            problems.append("can't be read: %s.csv" % name)

    want = None if extended else list(range(days + 1)) if start_day is None else list(range(int(start_day) + 1, int(start_day) + days + 1))
    if _file(out, name + "-days.csv", problems):
        try:
            got = [int(row["day"]) for row in _table(os.path.join(out, name + "-days.csv"))]
            if extended:   # it starts the day after the last day of the run it goes on from
                try:
                    last = int(_table(os.path.join(out, base + "-days.csv"))[-1]["day"])
                except Exception:
                    last = got[0] - 1 if got else 0
                want = list(range(last + 1, last + days + 1))
            if got != want:
                problems.append("%s-days.csv: days missing or out of order" % name)
        except Exception:
            problems.append("can't be read: %s-days.csv" % name)

    ends = ["-fams.csv", "-world.npz"]
    if not extended:
        ends.append("-fam.npz")
    if films:
        ends += ["-film.bin", "-film.mp4", "-strip.png", "-odd.json"]
        ends += ["-close-d%02d%s" % (int(day), end) for day in closeups for end in (".bin", ".mp4")]
    if genes and want:
        ends += ["-genes-d%02d.npz" % day for day in want]
    if bonds:
        ends.append("-bodies.csv")
        if films:
            ends += ["-bodies-film.bin", "-bodies-film.mp4", "-bodies-strip.png"]
    for end in ends:
        _file(out, name + end, problems)


def check(out, name, films=True, closeups=(), run_errors=()):
    """The problems of a finished run, empty = fine. closeups: the days whose close-up did start."""
    problems = []
    try:
        _check(out, name, films, closeups, problems)
    except Exception as e:
        problems.append("the check itself failed: %s" % type(e).__name__)
    try:
        problems += [str(e) for e in run_errors]
    except Exception:
        problems.append("the run's errors can't be read")
    return problems


def _next_line(out, name):
    """What the study page still needs, None for a run without a study."""
    try:
        doc = _doc(os.path.join(out, name + ".json"))
        study = doc.get("study")
        if not study:
            return None
        text = study_page._read(study_page.page_path(study)) or ""
        if doc.get("films") is not False and study_page.film_notes(text) is None:
            return "Next: Jay watches the films first, then write down what was seen in %s" % study
        if study_page.result(text) is None:
            return "Next: write the result in %s" % study
    except Exception:
        pass
    return None


def edges(out, name):
    """One line: do creatures pile up at the cube's edges in the run's last world? A note, never a problem of the run. No numbers."""
    try:
        import edge_check   # here, not above: it needs numpy and the sim's map, the rest of this file doesn't
        groups = edge_check.check(os.path.join(out, name + "-world.npz"))["groups"]
        bad = [k for k, g in groups.items() if g["verdict"] == "PILED UP"]
        few = [k for k, g in groups.items() if g["verdict"] == "too few"]
        if bad:
            return "CUBE EDGES: creatures PILED UP at edges with %s (PROJECTS/lines/lines.md; numbers: gpu/edge_check.py)" % " and ".join(bad)
        if len(few) == len(groups):
            return "CUBE EDGES: can't tell, too few creatures or places"
        return "CUBE EDGES: " + ("can't tell at edges with %s, the rest ok" % " and ".join(few) if few else "ok")
    except Exception as e:
        return "CUBE EDGES: not checked (%s)" % type(e).__name__


def report(out, name, films=True, closeups=(), run_errors=()):
    """check(), printed and kept in NAME-check.txt. Returns the problems."""
    problems = check(out, name, films, closeups, run_errors)
    try:
        head = "AFTER-RUN CHECK %s: %s" % (name, "%d problem(s)" % len(problems) if problems else "OK")
        text = "\n".join([head] + problems + [edges(out, name)])
        try:
            with open(os.path.join(out, name + "-check.txt"), "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        except Exception as e:
            text += "\ncould not write %s-check.txt (%s)" % (name, type(e).__name__)
        after = _next_line(out, name)
        print(text + ("\n" + after if after else ""), flush=True)
    except Exception:
        pass   # a console that can't show a character must not spoil a run
    return problems


def unfiled(repo_root, skip=None):
    """One line per study page that has no result yet, with its runs. skip: a page (path from the repo root) left out."""
    waiting, temp = {}, _temp()
    try:
        for folder, dirs, files in (step for home in homes(repo_root) for step in os.walk(home)):
            dirs[:] = sorted(d for d in dirs if not temp or _same(os.path.join(folder, d)) != _same(temp))
            for fname in sorted(files):
                if not fname.endswith(".json"):
                    continue
                try:
                    path = os.path.join(folder, fname)
                    if os.path.getsize(path) > BIG_JSON:
                        continue
                    study = _doc(path).get("study")
                    if not study:
                        continue
                    text = study_page._read(os.path.join(repo_root, str(study).replace("\\", "/")))
                    if text is None or study_page.result(text) is None:
                        if study != skip:
                            waiting.setdefault(study, []).append(fname[:-5])
                except Exception:
                    continue
    except Exception:
        pass
    return ["no result yet in %s (runs: %s)" % (study, ", ".join(runs)) for study, runs in waiting.items()]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run", nargs="?", help="FOLDER/NAME, no extension")
    ap.add_argument("--no-film", action="store_true")
    ap.add_argument("--closeups", default="", help="days whose close-up started, such as 1,8")
    ap.add_argument("--unfiled", action="store_true")
    a = ap.parse_args(argv)
    if a.unfiled:
        print("\n".join(unfiled(REPO)) or "Nothing unfiled.")
        return 0
    if not a.run:
        ap.error("give FOLDER/NAME or --unfiled")
    closeups = [int(x) for x in a.closeups.split(",") if x.strip()]
    out, name = os.path.split(a.run)
    return 1 if report(out or ".", name, films=not a.no_film, closeups=closeups) else 0


if __name__ == "__main__":
    sys.exit(main())
