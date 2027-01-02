# Kinmere

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25490665.svg)](https://doi.org/10.5281/zenodo.25490665)

Kinmere is an artificial-life evolution sim for one consumer GPU. Hundreds of thousands of small creatures live on a
globe under a moving sun: they eat the food the sunlight grows, move, split in two, mutate, and die. Every creature
carries a tiny brain (a small recurrent neural network) that is passed on and mutated at each split, so behaviour
evolves along with the body. Inspired by Fraser Price's *Neural Kimchi* ([@fraserpricee](https://x.com/fraserpricee)); written from scratch.

![Left: the planet with forests and lowlands. Right: glass creatures close up, some tied by bonds.](PROJECTS/release-0.3.6/kinmere-0.3.6.jpg)

*Both pictures are real steps of one world, drawn by the viewer's Quality look.*

## What makes it different

- **Whole-number physics.** Energy is integers on the GPU, so it is conserved exactly: food eaten, energy spent and
  energy left always add up to the same total.
- **Bit-for-bit replays.** Same seed and settings, same world, every run. Randomness comes from a hash of (seed, step,
  creature), never from a clock.
- **The GPU matches a CPU answer key.** Each GPU pass has a plain numpy version and tests that require both to give
  identical numbers.
- **Built to run on one home PC.** Target: a 16 GB consumer GPU (developed on an RX 7800 XT) through WebGPU, so it
  runs on AMD, NVIDIA and Intel alike.

## How it works (one step)

1. **Sun and field:** light falls on the half of the globe facing the sun and becomes food in the field under it;
   then food spreads to neighbouring squares and slowly decays.
2. **Eat:** creatures take food from their square (when several want the same food, it is shared out exactly).
3. **Senses:** each creature reads its surroundings (food gradients, light, its own energy) into its brain's inputs.
4. **Brain:** every brain thinks at once, turning senses + memory into a push.
5. **Move, pay, die:** creatures move, pay energy to live and move, and die when energy runs out, leaving detritus.
6. **Split:** creatures with enough energy split in two; the child gets a mutated copy of the brain.

Newer layers: forests (a slow living layer that banks sunlight and drops fruit), brain v2 (bigger brains with more
senses), dark lowlands where waste gathers, body genes, and bonds that can tie a child to its parent. `COMPACT-SUMMARY.md` section 1 (NOW) always says where the work stands.

## Download for Windows

The [releases page](https://github.com/JaytheEternal/K1N-M3R3/releases) has a zip with everything in it, from version 0.3.6 on: unpack it
and double-click `Kinmere.exe`. Nothing needs to be installed. A small world opens on the turning globe, already running. If your graphics
card can't run Kinmere, a message says what is missing. The program isn't signed, so Windows may warn you the first time.

The window has two tabs: Watch is the planet, Study adds every number and the graphs. "1995 look" in the View menu turns the clock back.

Useful keys: `space` pauses, the mouse turns the globe and zooms in, `L` switches the look, `A` hides the creatures, `B` goes back in
time, `P` saves a picture, `M` opens the Details window with every number.

## Requirements

To run it from source:

- Python with `numpy`, `wgpu` and `pillow` (pictures); `imageio-ffmpeg` too if you want study runs to write films.
- A graphics card and driver with the features `shader-int64` and `shader-int64-atomic-all-ops` (64-bit whole numbers, also in
  shared sums). The viewer stops at the start when one is missing.

```
pip install numpy wgpu pillow imageio-ffmpeg
```

## Running it

From the `gpu/` folder:

```
python start.py                      # start here: a small lowlands world with terrain, forests and bonds
python viewer.py                     # the older plain world: GPU, with brains, no terrain
python viewer.py --brains 0          # the same world with no brains (the control group)
python viewer.py --N 64 --seed 7     # a smaller globe (default 128), another seed
python viewer.py --help              # every setting
```

Long headless runs (logs + saves) use `baseline_run.py`:

```
python baseline_run.py --N 32 --brains 1 --name myrun
python baseline_run.py --resume <save file>
```

## Checking it

```
cd gpu
python run_checks.py          # the whole test suite; every test prints its own OK line
```

## How we work: test-driven, with independent checks

Kinmere is built by one person working with AI collaborators (see Credits), under a fixed order of work:

1. **Spec first.** Every feature or study starts as a written spec (`specs/`, `proofwork/spec-*.txt`, `proofwork/*/SPEC-*.md`)
   that states the rule exactly and, for studies, **pre-registers the prediction and the pass/fail rule** before any run
   (for example `proofwork/BP1-predictions-claude.txt`).
2. **One review of the spec.** A second model reviews the spec once; science questions go to an outside consult
   (`PROJECTS/consults/`, question and answer side by side).
3. **Proof before code.** A writer who sees only the spec writes the tests (the proof). The tests are then checked by
   planting bugs in the code (mutation testing): a proof that does not catch a planted bug is rejected.
4. **Code.** The code is written to pass the proof. Every GPU pass has a CPU numpy twin, and the tests require both to
   give identical numbers; energy ledgers must balance to the unit.
5. **One review per change**, then a fix round, then the commit. Reviews are kept in `reviews/` and `PROJECTS/reviews/`.
6. **Records.** Results go into a report (`PROJECTS/*-results.md`, `runs/*/`), the log (`NK-NOTES.md`), the track board
   (`TRACKS.md`) and the local-team scorecard (`LOCAL-TEAM-SCORECARD.md`). When a result disagrees with its prediction,
   the report says so and the wording is corrected rather than the rule.

The full checklist is `PREFLIGHT.md`; the hard rules are in `COMPACT-SUMMARY.md` section 2. Some workflow helpers
(`tools/run_batch.py`, `tools/run-review.ps1`, the pre-commit hook) call a separate local job harness that is not part of
this repository; the sim and its test suite in `gpu/` need only Python, numpy and wgpu.

## Layout

| folder | what is in it |
|---|---|
| `gpu/` | the sim: WGSL shaders, GPU drivers, the CPU answer key, the viewer, tests |
| `tools/` | project helpers (batch runner, GPU booking, preflight, linters) |
| `specs/`, `briefs/` | design specs and the build briefs given to the coding models |
| `proofwork/` | per-job specs, proofs, planted-bug attempts, batch scripts and their logs |
| `PROJECTS/` | study reports, outside consults, review records and helper scripts |
| `reviews/` | spec and code reviews |
| `runs/`, `research/`, `snapshots/` | study results, research notes, pictures and videos |
| `archive/` | older versions of the working notes |
| top-level `*.md` | working notes: NOW summary, log, tracks, docket, owner queue, partners, tools |

## Neutral labels in the notes

The notes were written on the author's own PC. Before publication, machine-specific details were replaced with labels;
the science, numbers from runs and the process are unchanged.

| label | stands for |
|---|---|
| `<KINMERE>` | this repository's root folder |
| `<WORKSPACE>` | the folder two levels above the repository (shared tools live there) |
| `<CODER-BENCH>`, `<HANDOFFS>`, `<DSH>` | sibling folders in `<WORKSPACE>`: the local job harness, shared hand-off files, an older harness |
| `<DEV-ROOT>`, `<HOME>`, `<USER>`, `<OLD-USER>` | the development drive folder, the Windows home folder and user names |
| `<UNSLOTH-DIR>`, `<DRIVE>` | the local model install folder, a drive letter |
| `<HOST-PC>` | the author's PC name |
| `<LAN-IP>`, `<ID>`, `<1PASSWORD-ENV-ID>`, `<PROJECT-MEMORY>` | a local network address, chat/session/account ids, a secrets-store id, an assistant memory folder |
| `<n>%` | an AI-plan usage reading (5-hour or weekly limit), removed as personal account data |

A pre-push hook (`git-hooks/pre-push`, which runs `PROJECTS/public-scrub.py --check`) keeps new notes the same way. It also
refuses unsigned commits.
Scripts that used fixed paths now find shared files relative to the repository; set `KINMERE_WORKSPACE` to point them
elsewhere.

## Run data

Bulk run data (`saves/`, `runs/**/*.npz`) is not in git. Every run is deterministic from its seed and settings, so any
run can be regenerated by re-running the script named in its report. Key runs are archived with the Zenodo record.

## Credits

Author: Jay the Eternal ([ORCID 0009-0005-4566-6337](https://orcid.org/0009-0005-4566-6337)).

Contributors:
- **Claude** (Anthropic): specs, reviews, analysis, coordination and some code.
- **Team Sylas**: the local team of open-weight models run in Unsloth Studio, which writes most of the code and proofs.
- **Gemini** (Google, via Antigravity): code reviewer and coder.
- **Vesper** (Meta Muse): coder. She also painted how she imagines this world: [Vesper's painting, not the sim](PROJECTS/art/README.md).

Commits carry co-author lines for each contributor that took part. Inspired by Fraser Price's *Neural Kimchi*; Kinmere
shares no code with it.

## Citing

See `CITATION.cff` (GitHub shows a "Cite this repository" button) and `.zenodo.json` for the archived record.

## License

MIT, see `LICENSE`. Copyright (c) 2026 Jay the Eternal.
