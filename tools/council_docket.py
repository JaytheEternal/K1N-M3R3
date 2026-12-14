"""council_docket.py - make the council copy of KINMERE-DOCKET.md (Owner 12/14: one docket; the council copy drops the
account/repo admin lines only). Usage: python -B tools/council_docket.py <out.md>. Prints every dropped line so a
human can check that only admin lines went (12/14: exactly the same 6 lines as the hand-made copy)."""
import re, sys
ACCT = re.compile(r"JaytheEternal|teamsylas|noreply|commit email|gh repo edit|created repo|made branch cpu-sim|"
                  r"ship in its OWN repo", re.I)
src = open("KINMERE-DOCKET.md", encoding="utf-8").read().split("\n")
keep, drop = [], []
for i, l in enumerate(src, 1):
    (drop if ACCT.search(l) else keep).append((i, l))
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(l for _, l in keep))
for i, l in drop:
    print("DROP", i, l[:100])
print("COUNCIL DOCKET OK", len(drop), "lines dropped")
