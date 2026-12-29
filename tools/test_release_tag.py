"""test_release_tag.py - only a tag with a good SSH signature, the same on the remote, may carry a release.
Throwaway repos, keys and a throwaway remote; the real repo is never touched."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gpu"))
import kin_tmp; kin_tmp.use(in_repo=True)  # noqa: E402
import release_tag as rt  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(("OK: " if ok else "FAIL: ") + name + ("" if ok else " " + repr(detail)))
    if not ok:
        failures.append(name)


def run(*a, **k):
    r = subprocess.run(a, capture_output=True, text=True, **k)
    assert r.returncode == 0, (a, r.stderr)
    return r.stdout


# ---- reading commands ----
def tags(c):
    try:
        return rt.tags_of(c)
    except ValueError as err:
        return "refused: " + str(err)


REL = "gh rel" + "ease "   # split, so that a shell command that carries this file does not look like a release
for name, command, want in [
    ("create", REL + "create v0.3.7 a.zip -t 'Kinmere 0.3.7'", ["v0.3.7"]),
    ("flags before the tag", REL + "create --title 'x y' -F notes.md --draft v0.3.7", ["v0.3.7"]),
    ("repo flag in front", "gh -R o/r rel" + "ease new v0.3.7", ["v0.3.7"]),
    ("after another command", "cd gpu && " + REL + "create v0.3.7; echo done", ["v0.3.7"]),
    ("two lines, PowerShell and sh", REL + "create `\n v0.3.7 \\\n --draft", ["v0.3.7"]),
    ("full path, .exe", '& "C:/Program Files/gh/gh.exe" rel' + "ease create v0.3.7", ["v0.3.7"]),
    ("a variable stays as written", REL + "create $TAG", ["$TAG"]),
    ("edit of the text only", REL + "edit v0.3.6 -F notes.md", []),
    ("edit that publishes a draft", REL + "edit v0.3.7 --draft=false", ["v0.3.7"]),
    ("edit to another tag", REL + "edit v0.3.6 --tag v0.3.7", ["v0.3.7"]),
    ("view", REL + "view v0.3.6", []),
    ("api read", "gh api repos/o/r/rel" + "eases", []),
    ("api write with a tag", "gh api repos/o/r/rel" + "eases -f tag_name=v0.3.7", ["v0.3.7"]),
    ("no gh at all", "git status", []),
    ("Windows paths", ".\\gh.exe rel" + "ease create v0.3.7; & C:\\tools\\gh.exe rel" + "ease create v0.3.8", ["v0.3.7", "v0.3.8"]),
    ("folder that ends in a backslash", 'cd "C:\\repo\\" && ' + REL + "create v0.3.7", ["v0.3.7"]),
    ("quotes inside quotes", REL + 'create v0.3.7 -n "say `"hi`" there" ; ' + REL + 'create v0.3.8 -n "say \\"hi\\" there"', ["v0.3.7", "v0.3.8"]),
    ("comment line", "# " + REL + "create\ngit status", []),
    ("help", REL + "create --help", []),
    ("CRLF line that goes on", REL + "create `\r\n v0.3.7", ["v0.3.7"]),
    ("other flags", REL + "create --target main --notes-start-tag v0.3.6 -R o/r v0.3.7", ["v0.3.7"]),
    ("api read with fields", "gh api -X GET repos/o/r/rel" + "eases -f per_page=10", []),
    ("api file of a release", "gh api -X PATCH repos/o/r/rel" + "eases/assets/5 -f name=a.zip", []),
]:
    check("command: " + name, tags(command) == want, tags(command))
for name, command in [("no tag", REL + "create --generate-notes"), ("api write, no tag", "gh api -X PATCH repos/o/r/rel" + "eases/1 -F draft=false"),
                      ("graphql, no tag", "gh api graphql -f query='mutation { createRel" + "ease(input: {}) { id } }'"),
                      ("open quote", REL + "create v0.3.7 -t 'oops")]:
    check("command refused: " + name, str(tags(command)).startswith("refused"), tags(command))

# ---- real tags ----
T = tempfile.mkdtemp(prefix="reltag-")
for v in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):
    os.environ[v] = os.devnull
for k in ("ours", "other"):
    run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", k, "-f", os.path.join(T, k))
with open(os.path.join(T, "ours.pub")) as f, open(os.path.join(T, "allowed"), "w") as g:
    g.write("me@example.com " + f.read())
repo, remote = os.path.join(T, "repo"), os.path.join(T, "remote.git")
run("git", "init", "-q", "--bare", remote)
run("git", "init", "-q", repo)
os.chdir(repo)
for k, v in [("user.name", "me"), ("user.email", "me@example.com"), ("gpg.format", "ssh"), ("commit.gpgsign", "false"),
             ("gpg.ssh.allowedSignersFile", os.path.join(T, "allowed")), ("user.signingkey", os.path.join(T, "ours.pub"))]:
    run("git", "config", k, v)
run("git", "remote", "add", "origin", remote)
run("git", "commit", "-q", "--allow-empty", "-m", "one")
run("git", "tag", "plain")
run("git", "tag", "-a", "note", "-m", "note")
run("git", "tag", "-s", "good", "-m", "good")
run("git", "tag", "-s", "unpushed", "-m", "unpushed")
run("git", "tag", "-s", "moved", "-m", "moved")
run("git", "-c", "user.signingkey=" + os.path.join(T, "other.pub"), "tag", "-s", "stranger", "-m", "stranger")
body = run("git", "cat-file", "tag", "good").replace("tag good", "tag forged").replace("\n\ngood", "\n\nforged")
with open(os.path.join(T, "forged.txt"), "w", newline="\n") as f:
    f.write(body)
sha = run("git", "hash-object", "-t", "tag", "-w", os.path.join(T, "forged.txt")).strip()
run("git", "update-ref", "refs/tags/forged", sha)
run("git", "push", "-q", "origin", "plain", "note", "good", "moved", "stranger", "forged")
run("git", "tag", "-f", "-s", "moved", "-m", "moved again")

check("signed and pushed passes", rt.released("good") is None, rt.released("good"))
for tag, word in [("plain", "plain tag"), ("note", "not signed"), ("stranger", "does not check out"), ("forged", "does not check out"),
                  ("missing", "does not exist"), ("unpushed", "not on GitHub"), ("moved", "different"), ("$TAG", "write the tag out")]:
    check("refused: " + tag, word in (rt.released(tag) or ""), rt.released(tag))
check("local: a signed tag that is not pushed yet passes", rt.signed(run("git", "rev-parse", "unpushed").strip(), "unpushed") is None)
check("local: a signed tag under another name is refused", "another name" in (rt.signed("refs/tags/good", "v0.3.7") or ""))
run("git", "remote", "set-url", "origin", os.path.join(T, "gone"))
check("refused when the remote cannot be asked", "could not be compared" in (rt.released("good") or ""))


def program(*a, text=""):
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "release_tag.py"), *a], input=text, capture_output=True, text=True)
    return r.returncode, r.stdout


run("git", "remote", "set-url", "origin", remote)
check("program: good command", program("--command", text=REL + "create good") == (0, ""), program("--command", text=REL + "create good"))
code, out = program("--command", text=REL + "create plain")
check("program: plain tag refused, says how", code == 1 and "NO SIGNED TAG: plain" in out and "tag -s plain" in out, out)
check("program: no arguments is a refusal", program()[0] == 1)

# ---- the push hook itself, in the throwaway repo (its other checks get a stand-in that passes) ----
os.makedirs("PROJECTS"), os.makedirs("tools")
for path in ("PROJECTS/public-scrub.py", "tools/push_notes.py"):
    open(path, "w").close()
with open(os.path.join(HERE, "release_tag.py"), encoding="utf-8") as f, open("tools/release_tag.py", "w", encoding="utf-8") as g:
    g.write(f.read())
run("git", "tag", "-s", "v0.9.1", "-m", "signed version")
run("git", "tag", "v0.9.2")
run("git", "tag", "-s", "v1.0", "-m", "too high")
run("git", "push", "-q", "origin", "HEAD:refs/heads/main")
run("git", "fetch", "-q", "origin")
for name, src, dst, passes in [("signed version", "v0.9.1", "v0.9.1", True), ("plain version", "v0.9.2", "v0.9.2", False),
                               ("signed under another name", "v0.9.1", "v0.9.3", False), ("1.0", "v1.0", "v1.0", False),
                               ("plain tag that is no version", "plain", "plain2", True), ("deleting a tag", None, "v0.9.2", True)]:
    sha = run("git", "rev-parse", "refs/tags/" + src).strip() if src else "0" * 40
    line = "refs/tags/x %s refs/tags/%s %s\n" % (sha, dst, "0" * 40)
    r = subprocess.run(["sh", os.path.join(ROOT, "git-hooks", "pre-push"), "origin", remote], input=line.encode(), capture_output=True)
    check("push hook: " + name, (r.returncode == 0) == passes, r.stderr.decode())

print("FAILED: %d" % len(failures) if failures else "ALL OK")
os.chdir(ROOT)
sys.exit(1 if failures else 0)
