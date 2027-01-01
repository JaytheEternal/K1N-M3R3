# test_saves_folder.py - the saves folder of this PC: chosen, missing, and never another drive's.  python -B gpu/test_saves_folder.py
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kin_tmp
kin_tmp.use()
import saves_folder as sf

sf.LOCAL_FILE = "saves-folder.test.txt"   # so that this PC's own setting, further up, is never read
os.environ.pop("KINMERE_SAVES", None)
top = tempfile.mkdtemp()
code = os.path.join(top, "repo", "gpu")
own = os.path.join(top, "repo", "saves")
drive = os.path.join(top, "drive")
for d in (code, own, drive):
    os.makedirs(d)
asked = []


def pick(answer, saving=True):
    asked.clear()
    return sf.pick(lambda: own, lambda want, old: asked.append((want, old)) or answer, code, saving)


def setting(text):
    with open(os.path.join(top, "repo", sf.LOCAL_FILE), "w", encoding="utf-8-sig") as fh:
        fh.write(text)


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        sys.exit(1)


worlds = os.path.join(drive, "worlds")
check("no setting: the viewer's own folder, no question", pick(True) == own and not asked)
setting("\n")
check("an empty setting counts as none", pick(True) == own and not asked)
setting(worlds + "\n")
check("opening asks nothing and makes nothing", pick(True, False) == worlds and not asked and not os.path.exists(worlds))
check("the chosen folder is made and used", pick(True) == worlds and os.path.isdir(worlds) and not asked)
check("nothing is left behind in it", os.listdir(worlds) == [])
gone = os.path.join(top, "gone", "worlds")
setting(gone)
check("drive gone, yes: the own folder", pick(True) == own and asked == [(gone, own)])
check("drive gone, no: nothing is picked", pick(False) is None and len(asked) == 1)
check("nothing was made in place of the drive", not os.path.exists(os.path.dirname(gone)))
setting(os.path.join("..", "drive", "worlds"))
check("a relative path counts from the setting's file", pick(True) == worlds)
check("opening with the drive gone asks too", sf.usable(gone, False) is False and sf.usable(worlds, False))
with open(os.path.join(top, "repo", sf.LOCAL_FILE), "w", encoding="utf-16") as fh:
    fh.write(worlds + "\n")
check("a setting written by PowerShell is read", pick(True) == worlds and not asked)
os.environ["KINMERE_SAVES"] = drive
check("KINMERE_SAVES comes first", pick(True) == drive)
print("SAVES FOLDER OK")
