# Neural Kimchi: plan proposal (2026-12-07, 6:40 PM EST)
Nothing here is decided: the Owner picks. Checks behind it: NK-NOTES.md.

## 1. What changed now that the project runs on the GPU host
- No more VM/host split: code, CPU tests AND GPU runs all happen in this window. No host-IP fixes, no handing steps to another window.
- But the GPU is now SHARED with the local model team: Qwen4 was using 15.1 of 16 GB at 6:38 PM. So:
  CPU work (spec, reference sim, tests) can run any time; a GPU sim run needs the LLM unloaded first, by the Owner's go.
- Local agents now = Unsloth workers (run-local-agent.ps1), not DSH/Ollama. The 12/4 research overlays are obsolete;
  research would be a `-Role research` worker with our webtool MCP.
- Python 3.13.17 is on the host (wgpu-py needs 3.11+, OK). numpy and wgpu are NOT installed yet.
- Possible snag: the folder name has spaces and brackets. The worker runner's test-command lock matches commands exactly;
  spaces may cause trouble. Fix options: a short work folder (e.g. <DEV-ROOT>\Documents\nk-work) or rename the project
  folder when the name is chosen.

## 2. Open decisions (from COMPACT-SUMMARY)
| # | Decision | Status |
|---|---|---|
| 1 | Claude usage share vs the bot | Changed: 3 resets by 12/15, all projects in parallel. Owner sets this window's share. |
| 2 | Q3 Flow-Lenia research (mass conservation) | Still open. Nice-to-have, NOT needed for milestone 1. |
| 3 | Install numpy (+ wgpu later): globally or in a project-only "venv" | New, needs the Owner. Claude suggests a venv (keeps the bot's Python clean, easier to package later). |
| 4 | Project name | Still open, no rush. |
| 5 | Work folder path (spaces issue above) | New, small. |
Already settled: stack (Python + wgpu), code split (agents = Python, Claude = spec + WGSL), energy-first design rules.

## 3. Cheapest first milestone
- M0 (Owner, ~5 min): approve install; Claude gives 3 paste-ready lines (make venv, pip install numpy pillow, later wgpu).
- M1 CPU reference sim with an energy test (no GPU needed, no NN yet):
  1. Claude writes a ~1-page v0 spec: ~5k particles, 128x128 field, 4 channels, one moving sunlight source, fixed simple
     chemistry, energy ledger. Rule: field energy + particle energy = start + sunlight added - decay removed, every step,
     to ~1e-9 relative error.
  2. A worker (other model than the coder) writes fixed tests from the spec (conservation, no negative energy, death at 0, split
     conserves energy).
  3. Qwen4 worker codes nk_cpu.py until tests pass; Claude reruns tests + reviews; Owner commits.
  4. Small bonus so the Owner SEES something: save a PNG of the field every N steps.
- M2 GPU probe (tiny): print the GPU name + limits (max buffer size) via wgpu. Answers the ">1 GB buffer" question.
- M3 first WGSL kernel (Claude): field diffuse/decay on the GPU, checked against the CPU version within tolerance.
  Then particles, then per-particle NNs.

## 4. Usage estimate (rough, Claude-side only; local models are free)
- This turn: small (reads + 2 notes files).
- M0: tiny. M1: spec ~1 medium turn, plus 2 worker briefs + verify/review ~1-2 turns. Guess: 10-20% of one 5-hour window.
- M2: tiny. M3: WGSL by Claude + check: one medium-to-large turn (10-<n>% of a 5-hour window).
- These are guesses; check the claude.ai usage screen. M1 uses the local model team for ~1-2 hours of GPU time:
  the Owner schedules that around the bot and fine-tune windows.

## 4b. Update 7:15 PM EST: fits the THREE-WINDOW-PLAN
- Usage share (old decision 1) is now settled by that plan: bot first, then most resources to Kimchi; shared pool;
  resets only when the weekly runs out; get_usage before heavy steps.
- GPU: M0 + the M1 spec need NO GPU, so they can run now while the bot holds the card (booked until ~7:30 PM).
  The M1 worker runs (tests + coding) wait for a free slot in GPU-BOOKING.md; M2/M3 need ALL LLMs unloaded (evening slots).
- Effort: M0 + M1 spec = Opus high is enough. Energy-ledger review and the M3 WGSL kernel = try xhigh; Claude will say
  before each such step so the Owner can switch.

## 5. Suggested next step
Owner says: (a) go/no-go on M0 install (venv or global), (b) go for the M1 spec (no GPU needed, can start now).
