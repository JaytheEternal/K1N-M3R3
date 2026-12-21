# SPEC TEMPLATE (shared original, coder-bench/tools)

WHAT TO CHANGE FOR YOUR PROJECT: the file paths, the test command style, the part-id letter (M1, S1, T5 ...).
A copy starts with: copied from SPEC-TEMPLATE.md (coder-bench) on <date>; changed: <what>.

Why this shape: tables are shorter than prose, a local model reads them reliably, and test_check (tool 3)
reads the INTERFACE TABLE to catch invented names. Every part id below must have at least one test named for it.
Plain ASCII only (brief_lint rejects anything else in a brief made from this).

---

SPEC <id> v<n> - <one-line title>
<author>, <stamp from stamp.py>. Status: DRAFT / OWNER OK <date> / REVIEWED / PROVEN.

## GOAL
One or two sentences: what changes for the Owner or the user when this is done.

## DECISIONS (Owner)
| id | question | answer | date |
|----|----------|--------|------|
| D1 | ... | ... | ... |

## FACTS THAT DO NOT CHANGE
Constants, file formats, the existing behaviour that must stay bit for bit (and how that is checked).

## INTERFACE TABLE
| part | name | signature | returns | notes |
|------|------|-----------|---------|-------|
| P1 | module.func | func(a: int, b: str = '') | list[str] | raises ValueError when ... |
| P2 | Class.method | ... | ... | ... |
Every name a test may call is in this table, spelled exactly (brief_make --interface copies this table into the brief). New names only; existing ones marked (exists).

## PARTS (one block per part id; exact edge values, exact printed words, exact exit codes)
Mark a part whose behaviour does NOT change with (exists): test_check expects tests of NEW parts to fail on the old code.
P1. <what it does>, in order. Edge cases with the exact value each gives:
    input -> output   (at least: empty, smallest, largest, one past the limit, a negative, the odd case)
P2. ...

## FILES
| file | change | line endings |
|------|--------|--------------|
| path/a.py | edit: P1, P2 | LF |
| path/test_a.py | new: the proof | LF |

## TEST LIST (the proof writer works from THIS spec only)
| test | part | checks | can fail because |
|------|------|--------|------------------|
| test_p1_empty | P1 | f('') == [] | empty input not handled |
The runner runs EVERY test (one failure does not stop the others) and prints FAIL: <test> <got vs want> per failure;
last printed line: <NAME> OK when all pass; exit 1 on any failure. Name each test after its part: test_p1_empty.

## PLANTED BUGS (Claude, after the proof passes; each one must make the test fail)
| bug | file | old -> new |
|-----|------|------------|
Every planted bug needs a TEST LIST row whose fixture tells the bug apart (12/12 lesson: test_check's first proof
caught only 5/14 because the list named edge cases no fixture covered). Safety rules that skip things by a WORD in a
path or command line need a test where that word appears innocently (on this PC: 'claude' in every user path,
'studio' in every -NoStudio flag both hid real cases).

## NOT IN THIS JOB
What is deliberately left out, so nobody adds it.
