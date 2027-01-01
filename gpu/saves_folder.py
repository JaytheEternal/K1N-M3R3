# saves_folder.py - where the viewer's Save and Open windows start, when this PC keeps its worlds somewhere else.
#
# The folder in the environment variable KINMERE_SAVES, else the one named on the first line of an untracked
# saves-folder.local.txt in this file's folder or any folder above it. Without either, the viewer uses its own saves folder.
import os
import tempfile

LOCAL_FILE = "saves-folder.local.txt"


def chosen(start=None):
    """The folder this PC asks for, or None when nobody set one."""
    path = os.environ.get("KINMERE_SAVES", "").strip()
    if path:
        return os.path.normpath(path)
    here = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    while True:
        try:
            with open(os.path.join(here, LOCAL_FILE), "rb") as fh:
                raw = fh.read()
            utf16 = raw[:2] in (b"\xff\xfe", b"\xfe\xff")      # what ">" writes in Windows PowerShell
            path = (raw.decode("utf-16" if utf16 else "utf-8-sig", "replace").splitlines() or [""])[0].strip()
        except OSError:
            path = ""
        if path:
            return os.path.normpath(os.path.join(here, path))   # a relative path counts from the file
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


def usable(folder, saving=True):
    """True when a world can be saved there, or opened from there when not saving. To save, the folder itself is made when it is missing, the one above it never:
    a drive letter that now belongs to another drive must not collect saves."""
    try:
        if not saving:
            return os.path.isdir(folder) or os.path.isdir(os.path.dirname(folder))   # not made yet: nothing saved so far
        if not os.path.isdir(folder):
            os.mkdir(folder)
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def pick(own, ask, start=None, saving=True):
    """The folder to start in. own() gives the viewer's own saves folder; ask(chosen, own) is called when the chosen
    folder can't be used and says whether to take the viewer's own instead. None = the user wants neither now."""
    want = chosen(start)
    if want is None or usable(want, saving):
        return want or own()
    old = own()
    return old if ask(want, old) else None
