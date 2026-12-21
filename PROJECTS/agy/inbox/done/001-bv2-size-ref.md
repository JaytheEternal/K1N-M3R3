# 001 bv2-size-ref
TASK: Build the CPU answer key for EVOLVABLE BRAIN SIZE (spec BV2 V11): a numpy module that holds brain v2 brains
at a maximum width of 32 hidden units with a per-creature active size h, plus its selftest. CPU only, no GPU.
It extends the existing reference WITHOUT editing it: import V2Brains and helpers from
<KINMERE>\proofwork\bv2\brain_v2_ref.py (read-only; put that folder on
sys.path at the top of your module; always run with `python -B` so nothing is written there).

SPEC: proofwork\spec-BV2.txt, block "V11 EVOLVABLE BRAIN SIZE" (the last block; read it whole). Background only:
V4 (per-birth draws), W8 (salt table), Part 1 (think maths), and
PROJECTS\consults\21-bv2-evolvable-size_answer_claude_science.md. Read brain_v2_ref.py (V2Brains.randomize,
copy_mutate with mut='birth', think, pool_size, birth_count, SALTS, BSALTS) before writing anything.

WHAT TO BUILD (class SizedBrains in bv2size/bv2_size_ref.py):
- __init__(n, I=64, HMAX=32, h0=16, seed=1, rnd=1, leak=0, rmul=0, gain100=0, r0=64, grow16=0, shrink16=None): shrink16 None means = grow16 (V11 is
  symmetric; the separate value exists only so tests can force one direction). Arrays shaped like
  V2Brains at H = HMAX (win n x I x 32, whh n x 32 x 32, wout n x 32 x 16, wr n x I x 8, bh n x 32, bo n x 16,
  HS n x 32) plus h (int32, length n). HMIN 4, step 4. mut is always 'birth' (V4).
- randomize(slots, key): founders are EXACTLY what V2Brains(H=h0, same n/I/seed/rnd/gain100/r0).randomize(slots, key)
  makes (use it), embedded in the top-left of the 32-wide arrays; everything else 0; h = h0.
- copy_mutate(children, parents, key, rate16=655, size=4, jump16=655, jump=32), order per V11: copy parent (h too;
  read all parents first so children == parents works) -> size step -> V4 draws over the ACTIVE pool -> bias step
  (bh over active units only, bo as today) -> HS = 0. The V4 draws and the bias step must produce, for a child of
  size h, exactly the numbers V2Brains would produce for an H = h brain with the same slot and key: same pool order
  (W_in[:, :h] flat i*h+j, then W_hh[:h, :h], W_out[:h], W_r rows REFLEX_ROWS), same BSALTS, same _mutate salts and
  index positions. Children of different h can be processed in groups by h.
- Size step (V11): two new salts SZ_GROW = 0x535A4700, SZ_SHRINK = 0x535A5300; hg = brain.hash3((key ^ SZ_GROW) & M, c, 0) & 0xFFFF < grow16,
  hs = the same with SZ_SHRINK and shrink16; grow if hg and not hs and h < 32; shrink if hs and not hg
  and h > 4.
- Grow: units j = h..h+3 get W_in[:, j] uniform -127..127, W_hh[k, j] for k < h uniform -127..127 then the fair
  scale of H = h0 (same formula as randomize: sign(v) * ((|v| * fair + 128) >> 8), fair = brain.fair_scale(h0,
  gain100)), bh[j] uniform -64..64. Hashes: brain.hash3(((seed ^ key) ^ (SZ_NEW + b)) & M, c, idx) with SZ_NEW =
  0x535A4E00 and b = 0 (win), 1 (whh), 2 (bh); idx = the flat position inside the NEW part (row-major over the new
  columns). Everything outgoing from the new units stays 0 (W_out rows, W_hh rows j incl. self and other new units).
  Note: the size step happens before the V4 draws, so the new units' weights are in the pool the same birth.
- Shrink: units h-4..h-1: all their win, whh (row AND column), wout, bh and HS set to 0; h -= 4.
- think(slots, X): the V2Brains.think maths on the 32-wide arrays (inactive units are all-zero, so they stay 0).
- Add the two size salts and SZ_NEW to a SIZE_SALTS dict at the top of the module, with a one-line comment
  "spec BV2 V11 / W8".

FILES ALLOWED (in your worktree Kinmere-agy, branch agy/001-bv2-size-ref):
  bv2size/bv2_size_ref.py (new), bv2size/test_bv2_size_ref.py (new), bv2size/README.md (new, 10 lines max).
  Nothing else. proofwork\ and the main checkout stay untouched.

ACCEPTANCE (all CPU; run from the worktree root; every check prints PASS or FAIL with numbers; the script ends with
"BV2 SIZE REF SELFTEST OK" only if all pass):
  Command: python -B bv2size/test_bv2_size_ref.py
  1. ZERO = IDENTICAL at h0 16: SizedBrains(n=512, I=64, h0=16, grow16=0) vs V2Brains(n=512, I=64, H=16,
     mut='birth'), same seed 7, randomize slots 0..255 key 11, then 20 rounds: copy_mutate(children 256..511 <-
     parents 0..255, then the next round the other way; key = 100 + round; rate16 655, jump16 655) and think() on the
     same random X (np.random.default_rng(5), int -127..127, shape 512 x 64) for all 512 slots. Every round: active
     weights, biases, HS and all 16 outputs byte-identical; every inactive weight/bias/HS exactly 0.
  2. ZERO = IDENTICAL at full width: the same as 1 with h0=32 vs V2Brains(H=32).
  3. GROW IS NEUTRAL: grow16 = 65536, shrink16 = 0, rate16 0, jump16 0,
     size 0. 256 parents at h 16 -> children at h 20. Fresh HS for both, the same X sequence for 64 steps: child
     outputs == parent outputs every step; the child's new W_in columns and W_hh incoming entries are not all zero;
     its new W_out rows and W_hh outgoing rows are all zero.
  4. SHRINK IS CLEAN: grow to 20, mutate a few rounds so the new units get outgoing weights, then shrink to 16 (grow16 0, shrink16 65536): all weights/biases/HS of units 16..31 are 0. Then grow again (grow16 65536, shrink16 0): the new units' values equal what the
     grow rule gives for that child and key (recompute independently in the test), not the old values.
  5. BOUNDS AND RATES: grow16 = 256, rate16 655, jump16 655, 200 rounds of 512 births starting at h0 16: h always in
     {4, 8, ..., 32}; observed grow and shrink shares each within 20 % of 256/65536 (print both shares and the h
     histogram); draws per birth = 56 for every h; pool size per h = 64h + h*h + 16h + 144 (print h 4..32).
  6. OLD KEY UNCHANGED: python -B <KINMERE>\proofwork\bv2\brain_v2_ref.py
     --selftest still prints BV2 REF SELFTEST OK (run it from its own folder; report the line).
  Run time target: under 2 minutes total on the CPU. If a check fails and the only fix would touch a file outside
  FILES ALLOWED, write the .blocked.md note and stop.

GPU: no. CPU only (0 minutes GPU; no booking needed).

OUT OF SCOPE: the upkeep cost (GPU pay step), anything in gpu\ or proofwork\, any change to brain_v2_ref.py or
bv2_evo.py, the BV2-S study, defaults other than those above. If the spec and this brief disagree, or something
looks like a science choice (e.g. a different grow rule), ask in outbox\001-bv2-size-ref.blocked.md.
