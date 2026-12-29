# session_tokens.py -- count the tokens of a Claude Code session, and say when it is
# time to write a handoff for a fresh session (at about 15 million tokens).
#
#   python -B session_tokens.py FILE          print the session's total, in millions
#   python -B session_tokens.py --hook        a UserPromptSubmit hook: reads one JSON
#       object from stdin, with transcript_path and session_id, and prints one plain
#       line when the session has passed 12 million, and one when it has passed 15
#       million, each once for a session. Otherwise it prints nothing.
#
# Memory of how far it has read, and what it counted, one small file a session, lives in the folder given with
# --state FOLDER, else in the environment variable KINMERE_TMP, else it reads the
# whole file and remembers nothing. Never in the user's home, the system's temp
# folder or on C: by itself. Nothing from the transcript is printed, stored or sent
# but numbers and the session id (message ids are kept only as hashes).
# Standard library only, for Python 3.15.
import hashlib
import json
import math
import os
import sys
import time

WARN = 12_000_000
HANDOFF = 15_000_000
STALE = 60                 # seconds after which a lock was left behind by a killed call
FIELDS = ("input_tokens", "cache_creation_input_tokens",
          "cache_read_input_tokens", "output_tokens")


def _number(value):
    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    return value if ok and math.isfinite(value) and value >= 0 else 0


def _hash(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def _count_line(line, counted):
    """One transcript line into counted {hash of message.id: its total}. Only assistant
    lines count, each id once with its last usage; anything broken is skipped quietly."""
    try:
        row = json.loads(line)
    except Exception:
        return
    if not isinstance(row, dict) or row.get("type") != "assistant":
        return
    message = row.get("message")
    if not isinstance(message, dict):
        return
    mid, usage = message.get("id"), message.get("usage")
    if not isinstance(mid, str) or not isinstance(usage, dict):
        return
    counted[_hash(mid)] = sum(_number(usage.get(name)) for name in FIELDS)


def read_from(path, offset, counted):
    """Read complete lines from offset on; returns the new offset. A half-written last
    line is left for next time."""
    with open(path, "rb") as f:
        f.seek(offset)
        for line in f:
            if not line.endswith(b"\n"):
                break
            offset += len(line)
            _count_line(line.decode("utf-8", "replace"), counted)
    return offset, counted


def total_of(path):
    """The session's total tokens, reading the whole transcript."""
    _offset, counted = read_from(path, 0, {})
    return sum(counted.values())


class _Lock:
    """One writer at a time for a session's memory file, by making a folder. Gives up after two
    seconds (held stays False) rather than hang a hook; a lock left by a killed call is removed."""

    def __init__(self, path):
        self.path, self.held = path, False

    def __enter__(self):
        for _ in range(200):
            try:
                os.mkdir(self.path)
                self.held = True
                break
            except OSError:
                try:
                    if time.time() - os.path.getmtime(self.path) > STALE:
                        os.rmdir(self.path)
                        continue
                except OSError:
                    pass
                time.sleep(0.01)
        return self

    def __exit__(self, *exc):
        if self.held:
            try:
                os.rmdir(self.path)
            except OSError:
                pass


def _state_folder(argv):
    if "--state" in argv:
        i = argv.index("--state")
        if i + 1 < len(argv):
            return argv[i + 1]
    return os.environ.get("KINMERE_TMP") or None


def _say(total, said12, said15):
    """The line to print (or None) and the two marks after it."""
    if total > HANDOFF and not said15:
        return ("This session has passed 15 million tokens. "
                "It is time to write a handoff for a fresh session."), True, True
    if total > WARN and not said12:
        return ("This session has passed 12 million tokens. "
                "Write a handoff and move to a fresh session soon."), True, said15
    return None, said12, said15


def hook(argv):
    """The hook itself. Whatever goes wrong: exit 0, nothing on stdout."""
    try:
        request = json.loads(sys.stdin.read())
        path, session = request["transcript_path"], str(request["session_id"])
        folder = _state_folder(argv)
        if folder is None:
            line = _say(total_of(path), False, False)[0]
        else:
            os.makedirs(folder, exist_ok=True)
            memory = os.path.join(folder, "session_tokens-%s.json" % _hash(session))
            with _Lock(memory + ".lock") as lock:
                if not lock.held:
                    return 0                  # another call is at it; the next prompt catches up
                line = _update(memory, path, session)
        if line:
            print(line)
    except Exception:
        pass
    return 0


def _update(memory, path, session):
    """Read what is new, write the memory file, give the line to print or None."""
    try:
        with open(memory, encoding="utf-8") as f:
            mine = json.load(f)
        counted = {str(k): _number(v) for k, v in mine["counted"].items()}
        offset, said12, said15 = int(mine["offset"]), bool(mine["said12"]), bool(mine["said15"])
    except Exception:
        offset, counted, said12, said15 = 0, {}, False, False
    if offset > os.path.getsize(path):        # the file got shorter: start again, the two lines too
        offset, counted, said12, said15 = 0, {}, False, False
    offset, counted = read_from(path, offset, counted)
    line, said12, said15 = _say(sum(counted.values()), said12, said15)
    with open(memory + ".tmp", "w", encoding="utf-8") as f:      # only the holder of the lock writes it
        json.dump({"session": session, "offset": offset, "counted": counted,
                   "said12": said12, "said15": said15}, f)
    os.replace(memory + ".tmp", memory)
    return line


def main(argv):
    if "--hook" in argv:
        return hook(argv)
    files = [a for a in argv[1:] if not a.startswith("--")]
    if len(files) != 1:
        print("usage: python -B session_tokens.py FILE   or   --hook [--state FOLDER]",
              file=sys.stderr)
        return 2
    print("%.2f million" % (total_of(files[0]) / 1_000_000.0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
