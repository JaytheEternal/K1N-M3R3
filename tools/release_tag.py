# release_tag.py - a release needs a tag that is signed with the SSH key. Refuses when it cannot tell.
# Why: publishing a release without a tag of our own lets GitHub make a plain, unsigned one, and Zenodo keeps it for good.
#   python -B tools/release_tag.py TAG            is this tag signed, and the same on GitHub?
#   python -B tools/release_tag.py --local SHA NAME   signed, under this name? (pre-push hook: GitHub does not have it yet)
#   python -B tools/release_tag.py --command      reads a shell command; refuses it if it publishes without such a tag
# Exit 0 = fine, 1 = refused, with the reason. git-hooks/pre-push and the local release guard call it.
import re
import shlex
import subprocess
import sys

VALUE_FLAGS = {"-F", "--notes-file", "-n", "--notes", "--notes-start-tag", "--target", "-t", "--title", "-R", "--repo",
               "--discussion-category", "--tag"}
PUBLISHES = re.compile(r"\bgh(?:\.exe)?[\"']?\s[\s\S]*?\b(?:release\b[\s\S]*?\b(?:create|new|edit)\b|api\b[\s\S]*(?:releases\b|(?:create|update)Release))")
HOW = ('Make it signed, then push it: git -c gpg.format=ssh -c user.signingkey="$HOME/.ssh/id_ed25519.pub" tag -s %s -m "%s"')


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=6)
    return r.returncode, r.stdout.strip()


def signed(name, tag):
    """None when the tag object `name` (a ref or its sha) carries a good SSH signature for the tag `tag`, else the reason."""
    code, kind = git("cat-file", "-t", name)
    if code:
        return "does not exist in this repo"
    if kind != "tag":
        return "is a plain tag, which cannot hold a signature"
    text = git("cat-file", "tag", name)[1]
    if "\ntag %s\n" % tag not in text.split("\n\n")[0] + "\n":
        return "was made under another name"
    if "-----BEGIN SSH SIGNATURE-----" not in text:
        return "is not signed with an SSH key"
    if git("verify-tag", name)[0]:
        return "has a signature that does not check out (or its key is not in the allowed signers file)"
    return None


def released(tag):
    """None when `tag` is signed here and GitHub has the very same tag, else the reason."""
    if not re.fullmatch(r"[A-Za-z0-9][\w.+-]*", tag):
        return "is not a plain tag name; write the tag out in the command"
    ref = "refs/tags/" + tag
    why = signed(ref, tag)
    if why:
        return why
    code, out = git("ls-remote", "origin", ref)
    if code:
        return "could not be compared with GitHub"
    if out.split("\t")[0] != git("rev-parse", ref)[1]:
        return "is not on GitHub yet, or is a different one there; push it first"
    return None


def tags_of(command):
    """The tags a shell command would publish under. ValueError when it publishes but the tag cannot be read."""
    if not PUBLISHES.search(command):
        return []
    text = re.sub(r"[`\\]\r?\n", " ", command)                  # a line that goes on
    text = re.sub(r"(?m)^\s*#.*$", "", text)                    # comment lines
    text = text.replace('`"', "").replace("\\", "/")            # PowerShell's quote inside a quote; Windows paths
    try:
        lex = shlex.shlex(text.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lex.whitespace_split, lex.commenters = True, ""
        words = list(lex)
    except ValueError:
        raise ValueError("the command could not be read")
    found, i = [], 0
    while i < len(words):
        if not re.search(r"(^|[\\/])gh(\.exe)?$", words[i]):
            i += 1
            continue
        end = i + 1
        while end < len(words) and not re.fullmatch(r"[;&|()]+", words[end]):
            end += 1
        found += _tags(words[i + 1:end])
        i = end
    return found


def _tags(args):
    plain, flags, k = [], {}, 0
    while k < len(args):
        a = args[k]
        if a.startswith("-") and len(a) > 1:
            name, eq, value = a.partition("=")
            if not eq and name in VALUE_FLAGS and k + 1 < len(args):
                k += 1
                value = args[k]
            flags[name] = value
        else:
            plain.append(a)
        k += 1
    if "--help" in flags or "-h" in flags:
        return []
    if plain[:1] == ["api"]:
        text = " ".join(args)
        if re.search(r"(?:^|\s)(?:-X|--method)[ =]?GET\b", text, re.I) or re.search(r"releases/\d+/assets|releases/assets/", text):
            return []
        writes = re.search(r"(?:^|\s)(?:-X|--method)[ =]?\"?(?:POST|PATCH|PUT)\b|(?:^|\s)(?:-f|-F|--field|--raw-field|--input)\b|(?:create|update)Release", text, re.I)
        if not writes or not re.search(r"releases\b|(?:create|update)Release", text):
            return []
        tags = re.findall(r"\btag_name=([^\s\"']+)", text)
        if not tags:
            raise ValueError("this writes to a release without naming its tag; publish with gh's own release command")
        return tags
    if plain[:1] != ["release"] or len(plain) < 2 or plain[1] not in ("create", "new", "edit"):
        return []
    if plain[1] == "edit":   # only an edit that publishes a draft or moves the release to another tag
        draft = "--draft" in flags and flags["--draft"].lower() in ("false", "0", "f")
        if not draft and "--tag" not in flags:
            return []
    tag = flags["--tag"] if plain[1] == "edit" and "--tag" in flags else plain[2] if len(plain) > 2 else None
    if not tag:
        raise ValueError("no tag is named, so GitHub would make an unsigned one")
    return [tag]


def main(argv):
    try:
        if argv == ["--command"]:
            tags, test = tags_of(sys.stdin.buffer.read().decode("utf-8", "replace")), released
        elif len(argv) == 3 and argv[0] == "--local":
            tags, test = [argv[2]], lambda tag: signed(argv[1], tag)
        elif len(argv) == 1 and not argv[0].startswith("-"):
            tags, test = argv, released
        else:
            print("usage: release_tag.py TAG | --local SHA NAME | --command")
            return 1
        bad = [(t, why) for t in tags for why in [test(t)] if why]
    except (ValueError, OSError, subprocess.TimeoutExpired) as err:
        print("NO SIGNED TAG: " + (str(err) if isinstance(err, ValueError) else "the check itself failed (%s)" % type(err).__name__))
        return 1
    for t, why in bad:
        print("NO SIGNED TAG: %s %s." % (t, why))
        if test is released and re.search("not signed|not exist|plain tag,", why):
            print(HOW % (t, t))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
