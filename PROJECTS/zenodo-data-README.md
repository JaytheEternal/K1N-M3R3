# Kinmere key runs (data record)

Run data for **Kinmere** (software: https://doi.org/10.5281/zenodo.25490665, code: https://github.com/JaytheEternal/K1N-M3R3).
Every Kinmere run is deterministic: the same seed and settings replay the same world bit for bit. This record holds the
runs the published reports rest on. Any other run can be regenerated from its seed with the script named in its report.

Each archive is a plain (uncompressed) tar of one run folder. Unpack it at the same path inside a checkout of the code
(`runs/<name>/` or `saves/<name>/`), and the analysis scripts and reports will find it.

| archive | what it is | report / script |
|---|---|---|
| `runs-f5-s1.tar`, `runs-f5-s7.tar`, `runs-f5-s8.tar`, `runs-f5-s9.tar` | study F5, seeds 1, 7, 8 and 9: brain ladder with the scrambled-brain control, spin-up, horizon series, branch save (`.npz`) | `PROJECTS/F5-results.md`, `PROJECTS/F5-DIAG-results.md`, `gpu/bp_ladder.py`, `gpu/bp_f5diag.py` |
| `runs-bv2-v2.tar` | brain v2 sense calibration (including `calib.npz` with the cover centre) and the evolution runs it fed | `PROJECTS/BV2-V1-calib-results.md`, `PROJECTS/BV2-V1ab-results.md`, `PROJECTS/BV2-V10-results.md` |
| `runs-bv2-smoke.tar` | brain v2 GPU smoke run (full vs scrambled brains) | `PROJECTS/BV2-smoke-results.md`, `PROJECTS/bv2_smoke.py` |
| `runs-bp-detect.tar`, `runs-bp-detect-2m.tar` | forest-world detection runs (D4): the first run and the longer `-2m` run | `PROJECTS/BP-RUN-D-results.md`, `PROJECTS/BP-D4-results.md`, `gpu/bp_detect.py` |
| `saves-c_s1_h96_s1.tar`, `saves-c_s1_h96_s2.tar`, `saves-c_s1_h96_s3.tar` | phase C (spec-S1, food-slope sense): arm S1-H96, the bigger brain (H96) with the sense, seeds 1 to 3; savegames at days 4, 8 and 12 of the year (`.kin`) | `proofwork/spec-S1.txt`, `proofwork/phase_c_analyze.py`, `proofwork/phase_c_snaps.py`, `snapshots/12_2026-12-12_phase-C-food-slope/` |

`.npz` files load with `numpy.load(path)`; `.csv` files have a header row; `.json` files hold the run summary the
report quotes. `.kin` saves continue with `python baseline_run.py --resume <file>`, run from `gpu/`.

Author: Jay the Eternal (ORCID 0009-0005-4566-6337). Contributors: Claude (Anthropic), Team Sylas (local open-weight
models in Unsloth Studio), Gemini (Google, via Antigravity).
