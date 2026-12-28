# test_look_choice.py -- the opening window (proofwork/spec-START.md, part D). Needs a screen, no graphics card.
import os
import sys
import tempfile

import kin_tmp
kin_tmp.use()
import look_choice as lc

BAD = []


def want(name, ok):
    print("OK  " if ok else "FAIL", name)
    if not ok:
        BAD.append(name)


def main():
    fast, slow = dict(step=2.0, off=9.6, on=12.0), dict(step=20.0, off=15.0, on=20.1)
    want("fast card: Quality", lc.advice(fast) and lc.advice(dict(fast, on=20.0)))
    want("slow card: Performance", not lc.advice(slow))
    want("words", lc.words("Test  Card 9", 8 * 2 ** 30 - 9 * 10 ** 6, fast) == ["Your graphics card is Test Card 9, with 8 GB of memory.",
         "On this PC a picture takes 12 ms in the Quality look and 10 ms in the Performance look.", "Recommended: Quality look."])
    want("words without name and memory", lc.words("", None, slow)[0] == "Your graphics card did not give its name."
         and lc.words("", None, slow)[2] == "Recommended: Performance look.")
    folder = tempfile.mkdtemp()
    want("nothing remembered", lc.load(folder) is None)
    for text in ("", "[]", "{\"look\": 7}", "{", "{\"look\": \"best\"}"):
        with open(os.path.join(folder, "start.json"), "w") as fh:
            fh.write(text)
        want("broken note %r is ignored" % text, lc.load(folder) is None)
    lc.save(folder, "performance")
    want("remembered", lc.load(folder) == "performance")
    lc.save(os.path.join(folder, "not", "there"), "quality")   # no error
    seen = {}

    def look_at(root, c):
        seen.update(pick=c["pick"].get(), warn=c["warn"].cget("text"))
        c["start"]()
    want("good card: Quality is chosen, nothing kept", lc.ask(["a", "b"], True, look_at) == (True, False) and seen == dict(pick="quality", warn=""))
    want("slow card: Performance is chosen", lc.ask(["a", "b"], False, look_at) == (False, False) and seen["pick"] == "performance")

    def insist(root, c):
        c["pick"].set("quality")
        c["show"]()
        seen["warn"] = c["warn"].cget("text")
        c["keep"].set(True)
        c["start"]()
    want("slow card, Quality all the same: a warning, then it is so", lc.ask(["a"], False, insist) == (True, True) and seen["warn"] == lc.WARNING)
    want("closed", lc.ask(["a"], True, lambda root, c: root.destroy()) is None)
    print("LOOK CHOICE OK" if not BAD else "LOOK CHOICE FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
