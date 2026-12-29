# session_tokens.py -- count the tokens of a Claude Code session, and say when it is
# time to write a handoff for a fresh session (at about 15 million tokens).
#
#   python -B session_tokens.py FILE          print the session's total, in millions
#   python -B session_tokens.py --hook        a UserPromptSubmit hook: reads one JSON
#       object from stdin, with transcript_path and session_id, and prints one plain
#       line when the session has passed 12 million, and one when it has passed 15
#       million, each once for a session. Otherwise it prints nothing.
#
# Memory of how far it has read, and what it counted, lives in the folder given with
# --state FOLDER, else in the environment variable KINMERE_TMP, else it reads the
# whole file and remembers nothing. Never in the user's home, the system's temp
# folder or on C: by itself. Nothing from the transcript is printed, stored or sent
# but numbers and the session id (message ids are kept only as hashes).
# Standard library only, for Python 3.15.
import hashlib
import json
import os
import sys
import time

WARN = 12_000_000
HANDOFF = 15_000_000
FIELDS = ("input_tokens", "cache_creation_input_tokens",
          "cache_read_input_tokens", "output_tokens")


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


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
    key = hashlib.sha256(mid.encode("utf-8", "replace")).hexdigest()
    counted[key] = sum(_number(usage.get(name)) for name in FIELDS)


def read_from(path, offset, counted):
    """Read complete lines from offset on; returns the new offset. A half-written last
    line is left for next time. If the file got shorter, start again."""
    size = os.path.getsize(path)
    if offset > size:
        offset, counted = 0, {}
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read()
    cut = data.rfind(b"\n")
    if cut < 0:
        return offset, counted
    for line in data[:cut + 1].splitlines():
        if line.strip():
            _count_line(line.decode("utf-8", "replace"), counted)
    return offset + cut + 1, counted


def total_of(path):
    """The session's total tokens, reading the whole transcript."""
    _offset, counted = read_from(path, 0, {})
    return sum(counted.values())


class _Lock:
    """One writer at a time for the memory file, by making a folder: two calls at the
    same time must not spoil it. Gives up after a while rather than hang a hook."""

    def __init__(self, folder):
        self.path = os.path.join(folder, "session_tokens.lock")
        self.held = False

    def __enter__(self):
        for _ in range(200):
            try:
                os.mkdir(self.path)
                self.held = True
                return self
            except FileExistsError:
                time.sleep(0.01)
            except OSError:
                return self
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


def hook(argv):
    """The hook itself. Whatever goes wrong: exit 0, nothing on stdout."""
    try:
        request = json.loads(sys.stdin.read())
        path = request["transcript_path"]
        session = str(request["session_id"])
        folder = _state_folder(argv)
        if folder is None:
            total = total_of(path)
            said = ()
            if total > HANDOFF:
                print("This session has passed 15 million tokens. "
                      "It is time to write a handoff for a fresh session.")
            elif total > WARN:
                print("This session has passed 12 million tokens. "
                      "Write a handoff and move to a fresh session soon.")
            return 0
        os.makedirs(folder, exist_ok=True)
        state_path = os.path.join(folder, "session_tokens.json")
        with _Lock(folder):
            try:
                with open(state_path, encoding="utf-8") as f:
                    state = json.load(f)
                if not isinstance(state, dict):
                    state = {}
            except Exception:
                state = {}
            mine = state.get(session)
            if not isinstance(mine, dict):
                mine = {}
            counted = mine.get("counted") if isinstance(mine.get("counted"), dict) else {}
            counted = {str(k): _number(v) for k, v in counted.items()}
            offset, counted = read_from(path, int(mine.get("offset") or 0), counted)
            total = sum(counted.values())
            said12, said15 = bool(mine.get("said12")), bool(mine.get("said15"))
            line = None
            if total > HANDOFF and not said15:
                line = ("This session has passed 15 million tokens. "
                        "It is time to write a handoff for a fresh session.")
                said12 = said15 = True
            elif total > WARN and not said12:
                line = ("This session has passed 12 million tokens. "
                        "Write a handoff and move to a fresh session soon.")
                said12 = True
            state[session] = {"offset": offset, "counted": counted,
                              "said12": said12, "said15": said15}
            tmp = state_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(state, f)
            os.replace(tmp, state_path)
        if line:
            print(line)
    except Exception:
        pass
    return 0


def main(argv):
    if "--hook" in argv:
        return hook(argv)
    files = [a for a in argv[1:] if not a.startswith("--")]
    if "--state" in argv:
        folder = _state_folder(argv)
        files = [a for a in files if a != folder]
    if len(files) != 1:
        print("usage: python -B session_tokens.py FILE | --hook [--state FOLDER]",
              file=sys.stderr)
        return 2
    print("%.2f million" % (total_of(files[0]) / 1_000_000.0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
