# v0.5 HOUSEKEEPING PASS - code tidy table (for the Owner's OK)

Nothing below has been changed yet. Mark each line OK / NO (or "OK all"); Claude then makes the moves and deletions in
the worktree and they land through YOUR commit (git history keeps every deleted file, so a delete is recoverable).
"Archive" = move into archive/ (still in the repo, just out of the way). Facts checked 12/11: who imports each file,
which docs mention it, whether the check suite runs it.

## A. DELETE - superseded copies (the live file next to them is the tested one)
| File | What it is | Why delete |
|---|---|---|
| gpu/globe_geom.CC1.py | Claude's reference copy from a 12/9 dry run | live globe_geom.py is tested + frozen-test guarded; nothing imports the copy |
| gpu/world_cpu.CC1.py | same, for world_cpu.py | same |
| gpu/snap_world.SNAP1.py | old copy of snap_world.py | same |
| cpu-sim/nk_cpu.CC1.py | same, for the v0 CPU sim | same (and see B1) |
| cpu-sim/test_nk_cpu.TW1.py | first frozen copy of the v0 test | superseded by TW2 (= the current test, byte-identical size) |

## B. ARCHIVE - finished work, kept for history
| Item | What it is | Why archive |
|---|---|---|
| B1 cpu-sim/ (whole folder) | the v0 FLAT-world CPU sim from 12/7 (M1) | the globe replaced it; nothing imports it; NOT the future M1N1 (that is the globe CPU sim gpu/globe_cpu.py) |
| B2 gpu/probe.py + gpu/probe-result-2026-12-08.txt | 12/8 GPU capability probe | question answered (wgpu limits); results quoted in notes |
| B3 gpu/budget_world.py + gpu/budget-runs/ | flat-world speed budget (G6 era) | superseded by budget_globe.py |
| B4 HANDOFF-2026-12-06-artificial-life-sim.md, PLAN-PROPOSAL-2026-12-07.md | first handoff + first plan | historic; the docket + summary replaced them |

## C. KEEP (checked, still useful)
| Item | Why keep |
|---|---|
| world_cpu.py, field_cpu.py, world_gpu.py, field_gpu.py, field.wgsl, particles.wgsl, snap_world.py | NOT dead: globe_cpu/globe_gpu still import world_cpu + field_cpu; the flat world keeps its tests |
| *.TW.py frozen tests (6 in gpu/, TW2 in cpu-sim if kept) | rule: retire a frozen test only after the code it guards is retired |
| brain_probe.py + brain_probe.wgsl + gpu/brain-runs/ | the brain-size study (next) reuses this H16/H40/H64 timing bench |
| check_*.py (7), bench_painter.py, budget_globe.py, track_clusters.py | picture/WGSL/speed checkers named in the specs; cheap; run by hand |
| proof_run_checks.py | the proof of the check suite itself |
| gpu/SPEC-*.md (3 copies) | byte-identical to specs/; workers in gpu/ read them (rule: keep identical) |
| briefs/ (133 files) | the record behind every scorecard row; option for later: one subfolder per version |
| painter_facts.txt | painter reference facts used in briefs |

## D. FROM THE NEW CODE-CLEAN LINTER (coder-bench/tools/code_lint.py, run on the whole repo 12/11: 20 findings)
Good news first: the live gpu/ code has NO dead functions. Everything it found:
| Finding | Verdict | Why |
|---|---|---|
| 13 COPY files | = section A + the frozen tests in C, plus ONE new: reviews/J1/label_checks.LBL1.py -> DELETE | old copy of a review helper; its 2 DEAD functions are only in the copy |
| IMPORT gpu/viewer.py:824 unused messagebox | FIX (remove the line, local team) | a leftover tkinter import inside a function; harmless but noise |
| IMPORT gpu/world_cpu.py:4 unused math (+ its .CC1 copy) | FIX the live file (local team) | harmless; world_cpu is part of the frozen CPU feature set, an unused import is not a feature |
| IMPORT gpu/test_field_globe.py:5 unused math (+ .TW copy) | KEEP | the test has a frozen .TW twin that must stay byte-identical; touching it breaks the freeze check |

The memory linter (coder-bench/tools/mem_lint.py) reports 0 findings on the restructured memory; on the OLD files it
flags 14 STATUS lines and the 86.7 KB notes, so the 0 is a real pass, not a blind tool.
