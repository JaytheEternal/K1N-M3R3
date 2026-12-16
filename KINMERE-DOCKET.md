# KIN-mere docket (ideas + plans in one place)
Started 2026-12-09 by Claude at the Owner's request. The Owner decides everything; this file only keeps track.
Status: DONE / NOW / NEXT / LATER / IDEA (not decided). "Owner OK" = the Owner approved the direction.
Sources folded in: HANDOFF-2026-12-06 (goals), PLAN-PROPOSAL-2026-12-07, COMPACT-SUMMARY decisions,
specs/IDEA-bonds-eating.md (B1-B9). Add new ideas at the bottom of their section with a date.

## 0. ORDER NOW (Owner 12/14 ~5:05 AM after council 02; the ONE authoritative order; replaces 0b and 0c below)
BRAINS ARE A REQUIREMENT (Owner 12/13, unchanged): brain v2 runs on its own track alongside (draft + hooks in 0b item 4).
DONE: CF1 (colour-by-family + overflow guard); FP1 S (sense table + sunlight layer); FP1 E1 (energy cap); FORESTS F-c
  (tree store, fruit, detritus; proven, pushed 7ad57d8). Brain gate done (weak real pull ~1/7 of smell).
1. CHEMISTRY = FORCES IN THE WORLD (Owner 12/14 3:55 AM): inherited per-channel gains push creatures along each channel's
   relative slope, ADDED after the smell/brain push, before the speed clamps. CH1 = Gate 0 build + proof (spec
   proofwork/spec-CH1.txt v2: presets A+B / A-only / B-only, one chemistry-genome block with reserved words for poison
   signs + glue, fixed push order for later bond springs). CH1 BUILT + PROVEN 12/14 9:34 AM: test_ch 8/8, planted 21/21,
   suite 34/35 (flaky headless_gpu), chem off = byte-identical; awaits Owner commit. NEXT: Gate 1.
2. GATE 1: calibration run, then fixed phenotypes A-only / B-only / A+B x k {0, low, mid, high}; report force vs noise,
   dispersal, segregation WITHIN forest squares only, food intake per creature (council 02).
3. POISON STUDY (Study B) with forces OFF: absorbing a channel can destroy energy (inherited sign).
   12/15: BUILT + titrated (spec proofwork/spec-PZ.txt): poison_f16 dial, mutual, ledger-exact; F_MID 4096; 2 x 2 DONE 12/15 10:45 AM
   (CONTROL ok, CS1 1/3 near miss, CS2 3/3; spec-PZ STEP 2 RESULT); FULL = territories (stalled front, CS 27).
   CS 27: forces-on 2 x 2 arms used the ASYMMETRIC preset 1 (favours B) -> any poison x forces question needs a symmetric preset;
   OWNER DECIDED 12/15 1:01 PM: STANDARD POISON = 1/16 (poison_f16 4096) for now; FULL kept as a setting (brain-stage candidate).
   Day-8 FULL check DONE 12/15 3:35 PM: every world fixed (FULL 0.5/3.6/5.6 d, 1/16 3.5/4.1/5.8 d), no stalled front; daily tide =
   recolonisation ratchet (CS 28). Owner: fixed-family results are BASELINES, not verdicts.
4. STUDY A = proofwork/spec-SA.txt v2 (Owner + CS 28, 12/15): random founders, TOXIN channel ch3 (maker pays, contact harm
   12/15 11:21 PM RESULT (spec-SA STEP 2): toxin-making gave makers no detectable advantage (paired with CTRL) and fell to the mutation floor in all arms; EXTEND voided as a stated deviation (Owner). Next: BP-1.
   BP-1 = proofwork/spec-BP1.txt v1.1 (OWNER OK 12/15; CS 31+32): versions A food chain / B two webs (sun_split16), detect-first
   invasion picks. 12/16 3:14 PM: BP-CODE1 (options + sun split incl. forest capture + fruit, Owner B) + BP-CODE2 (diet-linked waste,
   harm/immunity in the fair-share demand, set_bp_dials, bp_world.branch) tasks + briefs, TASKS OK. OWNER A: arms branch from
   a REAL SAVE -> F-e forest saves FIRST (savegame refuses forest worlds), then the BP-CODE batch, BP-PROOF, BP-RUN.
   used up as it hurts, tolerance costs running energy), genes mutate, BOTH speeds, 4 arms (OFF/ON/SCR/CTRL), RPS registered.
   12/15 6:32 PM: SA-CODE + SA-PROOF built and proven (proof fix 1 for 4 planted survivors). OWNER + CS 29: run Study A AS CODED
   (+ report-only association D / corr(w3,tau) / X load) as the UNLINKED baseline; then STUDY BP-1 = Owner's diet BY-PRODUCT
   chemistry (waste kind follows diet on a fixed ring i -> i+1, write recipe derived from absorb, immunity by own write share,
   waste = food for the next guild but harmful by contact, pure harm to the rest; controls HARMLESS / UNLINKED (= Study A) /
   NO-IMMUNITY / TABLE PERMUTATION). Spec written while Study A runs; CS reviews it first.
   12/15 8:24 PM: TITRATION done (hz_mid 128, tc16 6287, mk16 26070; makers collapsed at the placeholder cost); 24 main runs running.
   Original framing: STUDY A (evolving gains) INSIDE the poison world. Primary = chemistry genes under selection (Claude Science) + one
   lineage's trail changing ANOTHER lineage's movement (GPT-council). Family clustering is reported only (habitat- and
   write-corrected); a kin null never stops chemistry (council 02, all four seats).
5. BRAIN V2 (own track, in parallel): sense table rows for chemistry slopes; outputs 4-7 modulate field writes.
6. BONDS B1-B7 -> EATING B8 -> STEALING B9 (section 3; bonds = the kin / body route, NOT Neural Kimchi's sticking).
SIDE WORK: F-d viewer forest tint; F-e forest logging ('trees' sense) (F-e SAVES moved onto track A 12/16, before BP-CODE); run_batch fixes (spec-BT2 incl. X9 unload before the suite).
OPEN (Owner): does brain-gated writing (v2 outputs 4-7) REPLACE the mandatory write tax or sit ON TOP of it? (Claude
  Science reads 'on top'; Gemini read 'replace'.) How do chemistry forces act on bonded bodies (per cell or per body)?
Council copy of this docket: python -B tools/council_docket.py <out> (drops account/repo lines only).

## 0b. BRAIN V2 NOTES (from the 12/13 8:57 AM order, superseded by 0; its items 1-3 are in archive/KINMERE-DOCKET.before-1214-order.md)
4. Brain design v2 (in parallel, built after groundwork): 05 tune first (zero code), then reflex + leak with a larger reflex
   scale, judged by the corrected bars (V/L >= 2x, M/V >= 0.03); its study bundled into a feature study.
   BRAIN v2 DRAFT (Claude Science 08, 12/13 9:02 AM; reviews/08-owner-direction-brains_answer_claude_science.md): sense TABLE in world
   params (new senses = rows, not shader code), RELATIVE slope (per cent better over there; fixes S1b), reflex 64x8 (+-64),
   leaky memory H32 (h += (new - h) >> 2), O 16 typed outputs (push, split, child share, field write 4-7, bond 8-11, message
   12-15), rare big mutation steps, brain-format version in saves. Estimate ~0.53x numbers/brain -> 4-day run ~150-180 s
   (vs 256 s): v2 may make the sim FASTER (cf. Owner's speed-for-brains prediction). Adopt if delta >= +1.5, >= 7/8 seeds,
   reflex weight rises in S1 only, no slower than today.
   GROUNDWORK HOOKS for item 2 (patches spec must include): senses pass built around the sense table (today's rows only;
   relative slope + 'light on own square' as rows, default off = bit-identical); log chemotactic index with smell-0 and
   smell-0.5 controls + channel-0 intake per creature-step; recorder samples ~2,000 (inputs, outputs) rows per quarter day.
   Poison: senses read ANY channel (slots 4-11 reserved). Field writes, if before v2: output rows 4-7 of a 16-output layout.
   CF1 hook (empty family.csv summary column) NOT added: CF1 is Owner-approved as written; add the column with v2.
   CLAUDE SCIENCE 11 (12/13 10:43 AM, research alignment): design principle - ask of every feature 'what new DECISION does this give a
   creature?'. Proposal for v2's sense table (NOT in FP1 unless the Owner adds it): 'neighbours here' + 'neighbour slope u/v'
   (crowd density + gradient; shortest route to flocking / crowd avoidance without bonds). First v2 questions: (1) does habitat
   choice evolve, how fast; (2) do lineages split into behavioural species (per-family fingerprints; colour-by-behaviour view);
   (3) is memory used (night vs day, no clock sense); (4) evolvability on a new rule (poison); (5) collective behaviour with a
   neighbour sense (neighbour-velocity correlation).
Brain gate DONE: weak real pull (~+0.4 units, ~1/7 of smell), not enough for brain-output features yet
(runs/brain_gate_full/GATE.md). Future full-start gates: no rule A; effective families + bootstrap CI.

## 0c. Order of 12/13 4:49 AM (superseded): text kept in archive/KINMERE-DOCKET.before-1214-order.md

## 1. Version order (Owner OK)
| # | Step | Status |
|---|---|---|
| v0 | CPU reference sim: field + creatures + energy ledger | DONE |
| M3/M4 | Field and creatures on the GPU, bit-exact vs CPU | DONE (12/8) |
| v0.2 | THE GLOBE: cube-sphere world + planet sun (G1-G6, J1-J4) | DONE 12/9: GPU == CPU bit for bit; ~225k creatures at ~92 steps/s |
| v0.2b | Nature-map colours (reusable by the live viewer) | DONE 12/9 |
| v0.3 | LIVE VIEWER + pause/speed controls (+ symbols, population, menus) | DONE 12/9 |
| v0.4 | Snapshots + rewind (save/load a world, roll back a bad tweak) | DONE 12/10 (+ v0.4.1 controls guide) |
| v0.5 | BRAINS (first layer) + recorded no-brain baseline | NOW: specs/SPEC-v0.5-brains.md DRAFT 12/10 |
| layers | bonds -> eating -> stealing (section 3) | LATER, one toggleable layer at a time |

## 2. Brains (Owner OK 12/9)
- i8 whole-number brains, ~10k numbers per creature (fits: ~4 GB at 400k creatures). Real brains come after the globe
  because senses depend on the world's geometry.
- IDEA: energy cost that grows with brain size, so complexity must earn its keep.
- S1b SENSE SCALE (Claude 12/12 5:21 PM, fixture probe): S1 reads slope >> 10, tuned for N 128 / sun 6000 year-end worlds
  (median |d| ~24k). Food per square grows like sun_total / squares, so a small N 32 world reads the cap ~88% of the
  time (median |d| ~3.5M). A size-free sense would scale by the mean food per square. Not needed for Phase C (fixed
  settings); revisit before worlds of other sizes are compared.
- FIELD OVERFLOW NEAR u32 MAX (Claude 12/12 6:27 PM, S1 planted-bug work): a square set to 4,294,967,295 reads ~9 million after ONE
  field step (diffusion/decay wraps). Real values are ~millions, so harmless today; a guard (or a proof that values
  can never get near 2^32) belongs with any feature that piles food up (bonds, storage, sun boosts).
  UPDATE 12/13 7:25 AM: DETECTION ALREADY EXISTS (CPU + GPU overflow flag at every pile-up point, proven by test_field_globe J1d);
  we both forgot it. What was missing is the REACTION -> spec CF1 G1-G4 (Owner OK). Headroom today ~10,000x.
  FINDING 12/13 9:27 AM (CF1 proof): CREATURE ENERGY, not the field, is the real overflow risk in SMALL worlds. N16, room 4,000,
  sun 6,000 overflows at step 393: once the world is full, births are blocked and energy piles up (E max 58M -> 410M by
  step 100). Owner N128 / 450k world: E max ~2.4M (fine). The guard now stops it. OPEN (Owner's call, sim change): cap
  creature energy, or let a full world's surplus go somewhere (decay / spill to the ground)? Matters for small test worlds
  and for any feature that lets energy pile up (storage).

## 3. Multicellularity: bonds, eating, stealing (Owner OK as direction 12/9; specs/IDEA-bonds-eating.md)
Order: brains -> bonds B1-B7 -> eating B8 -> stealing B9. Option: test bonds BEFORE brains with plain genes.
- B1 bonds form at birth (parent-child); later toggle: touching creatures bond if "glue genes" match.
- B2 two-half energy pore per bond (both valves open, flows downhill; pumping uphill costs extra).
- B3 messages through bonds (2-4 numbers), so relatives can become different cell types.
- B4 senses per bond (partner energy, last net flow) so a body can notice a parasite.
- B5 let go (cut a parasite; a child leaves to start a new body).
- B6 body physics: bonds act like springs, up to 6 bonds per creature.
- B7 parasites are not banned: victims get the tools; metrics track net-taker bonds.
- B8 eating: "bite" + "armour"; bites are not 100% efficient (ledger stays exact).
- B9 stealing traits from prey (kleptoplasty, gene transfer to the next child, later brain-piece transplant).
- Pictures: each bonded group gets ONE shared colour (group id at snapshot time). Reserved in the colour module.

## 4. Richer environments (HANDOFF goal 2; one variable at a time, each must be SENSABLE)
- IDEA: walls/barriers (isolated regions -> populations diverge).
- IDEA: several resource types or patches (more ways to make a living); sunlight "flavours" per region.
- 12/13 9:50 AM OWNER IDEA: WEATHER limits the sun's reach (clouds, overcast, rain, thunderstorms). Claude: a slow moving cloud field that shades sunlight; rain could be what REFILLS forest soil -> a second, independent driver of forest movement (FP1 forests first, weather as the next layer).
- 12/13 10:55 AM OWNER IDEA (viewer, for the later graphics pass): trees and clouds drawn in nice detail, BUT (a) an OPACITY SLIDER for trees and one for clouds is a MUST-HAVE, so creatures can still be studied accurately under forest/weather cover; (b) their look must work on BOTH the Black and White background modes. Groundwork now: FP1 draws forests as their own layer (never baked into the ground colour), so a per-layer opacity is just a blend weight later.
- IDEA: movement-cost zones (thick/thin medium); terrain = read-only field channels (walls, viscosity, minerals).
- IDEA: hazard zones that drain energy.
- IDEA: change over time: seasons (the globe already has tilt + year), drifting hazards.

## 5. Other mechanics
- DONE: nutrient recycling (dead creatures leave detritus in channel 1).
- IDEA: heritable mutation rate; limited lifespan.
- Predation = B8 above.

## 6. Metrics (HANDOFF: build early)
- DONE: population, births, deaths, exact energy ledger every step.
- NEXT: number of distinct lineages, energy flow per channel, average bonded-group size (after bonds).

## 7. Pictures + viewer
- DONE: snap_globe.py (cube net + world map, contact sheets); first globe pictures 12/9.
- NOW: nature map (Owner chose option A 12/9): night/day shading, green food, brown detritus, blue chemicals,
  creatures as small dots (hue = diet genes so kin match, brightness = energy), legend. Colour code in a reusable
  module so the v0.3 live viewer uses the same look.
- 12/9 relative hue + 1-px dots DONE (snapshot 05). Owner feedback: creatures are hard to tell from the ground with
  the new hues; a variety of colours (like the Neural-Kimchi images) is wanted; tune colours as key sim parts arrive.
- LATER: colony colour per bonded group (section 3).
- v0.3 viewer (Owner 12/9): Phase A tkinter viewer now (auto-fit to the screen it starts on; toggleable graphs);
  Phase B GPU painter only if needed. RELEASE REQUIREMENT (Owner 12/9): the viewer must fit ANY monitor before we
  ship: resizable window that rescales the picture live, graphs beside OR below by window shape, minimum size for
  small laptops (1366x768), crisp on 4K / Windows display scaling (DPI aware), any monitor in a multi-screen setup.
  Owner's own screens: 2K primary (2560x1440) + 1080p secondary.
- 12/9 viewer live test, 3D globe view, rotation, GPU painter: DONE (history in archive/KINMERE-DOCKET-history.md).
- Viewer lag when moving the window: sim + drawing + window share ONE thread -> move the sim to a background
  thread in the responsive-layout job (V3A-2).
- OPEN QUESTION (12/9): bright white square blocks = PROVEN crowds (235-518 creatures on one square, every channel
  30-100x higher: a feeding hotspot feedback loop). Reddish round blobs (screenshot step 7188) = UNEXPLAINED: kin
  colour clusters DISPROVED (hue spread = random), detritus halos DISPROVED (halo is grey-blue, detritus only 1.4x).
  12/9 Owner zoom x4.8 (snapshot 06): the soft patches are BLOCKY at square size = ground colour, not creature dots;
  consistent with the measured brighter grey-blue halos (all channels up) around crowds. Reddish tint: still open.
- 12/9 ~7 PM Owner (sphere, step 1053, ground x0.25): crowds look EVENLY SPACED, almost a lattice; zoom x7.5 shows
  one crowd = exactly one square + a fringe, all colours mixed. HYPOTHESIS (untested): catchment competition (local
  attraction + wider depletion = Turing-like spots). CHEAP TEST for the local team: nearest-neighbour distances
  between crowd squares vs a random layout (lattice = tight spread).
- 12/9 7:07 PM Owner (sphere x64, steps 4210-4594): clusters form in the densest (day-side) area from the start,
  DRIFT toward the night edge and DISSIPATE. Births/deaths chart oscillates in waves. HYPOTHESIS (untested): the
  camera follows the sun, so ground-anchored clusters are carried by the planet turning into night, where food
  stops and they starve; the wave = the day/night cycle. TESTS: (1) net/map view (ground fixed): clusters should
  stay put while the light passes; (2) wave period of births/deaths == one day length (sun_vector period).
  7:13 PM RESULT (Owner, map view steps 19762-22194): clusters do NOT stay put; the cluster field moves WITH the
  daylight across the ground -> ground-anchored hypothesis DISPROVED. Open: MIGRATION (crowds travel with the light)
  vs WAVE (die at dusk, form at dawn). TEST: track crowd squares every few steps, link nearest neighbours frame to
  frame (long tracks = migration). 7:20 PM step 53298: fewer, sparser clusters (early transient?). Baseline worth
  recording BEFORE brains (a control to compare brain behaviour against).
  Owner 7:22 PM: YES, run the tracking job alongside the painter (T1-TRACK started).
  7:29 PM RESULT (gpu/track_clusters.py, steps 15000-17384, bookkeeping OK): WAVE. Crowds are STATIONARY (1% of
  the sun's angular speed) and SHORT-LIVED (median 32 steps, p90 224); they form where the sun is high (dot 0.75).
  The cluster FIELD follows the light while its members stay put. (Short lives partly = flicker at the 100-creature
  threshold.) Report: reviews/cluster-track.txt.
- IDEA (Owner 12/9): DETAILED CREATURES instead of 1-px squares: shape by dominant diet gene (e.g. circle / triangle /
  diamond / square for the 4 channels; also helps colour-blind viewers), size by energy (ROW_E), a short heading tick
  from velocity (ROW_VU/VV); drawn only when zoomed in (>= ~4x). Build as a painter detail pass at SCREEN resolution
  (Phase B2, after the basic GPU painter). Later: body plans when bonds (B1-B7) exist.
  12/9 8:40 PM: SPEC DRAFTED -> specs/SPEC-v0.3C-creature-shapes.md (jobs P5a window painting, P5b symbols, P5c
  viewer, P5d bench). APPROVED 8:50 PM: D1-D5 as recommended; Owner: must not limit multicell shapes
  later -> forward rule in the spec (display only, one symbol per cell, bond lines drawn on top).

- DONE 12/13 (founder slider built, MENUTEST OK) FOUNDER SLIDER (Owner OK 12/13 3:50 AM): New world panel 'start creatures' box -> log-scale slider 1..capacity + quick picks 5 / 1,000 / 25,000 / 300,000 + a hint line (few founders = one lineage's history; many = selection among variety). Default stays; the user chooses, no guardrails (Owner: freedom and choice for the end user, in the spirit of Kinmere). Founder k is the same creature at every n0 (nested), so turning the wheel ADDS founders. Science runs keep fixing n0 per experiment. Build after phase CT (gpu/ untouched while a batch runs).

- VISUAL APPEAL (Owner reminder 12/13 4:49 AM, ongoing, low priority; REFERENCE FOLDER research/visual-reference/ - README index,
  Fraser video stills, inspiration screenshots; read it before any viewer work): keep making the sim nicer to look at as features land; never
  drop it across compactions.
- FOOD CONTOUR BANDS (Claude Science 04, 12/13 5:46 AM; its 'most interest for least work' pick): darken the painter where
  fract(k * log(food)) is near 0. This shows the invisible food gradient as rings / fronts, which is what makes Fraser F1
  striking. It is also a RESEARCH view: you can see followers climb the bands. Pair it with colour-by-family. Ranked
  above glow / lighting.
- UNIVERSE SEARCH PREP (Claude Science 04): the bottleneck is labels (emergence metrics), not the model. Keep ONE table
  (settings + final metrics per run) = the future surrogate's training set. Start with a one-overnight sensitivity
  sweep (Latin hypercube, small worlds); add a surrogate + ensemble disagreement later. Predict the mean over 2-3
  seeds. Also supports RICHER ENVIRONMENTS (patchy / moving food sources) as brain-free variety.
- TRAIL LOOK (Owner question 12/13 4:49 AM, with poison trails): helping vs poison trails must look different. Proposal: one
  DIVERGING scheme (a cool hue for helpful chemicals, a warm/magenta hue for poison, neutral grey where they cancel),
  colour-blind checked with the dataviz validator, plus a legend and a view toggle (show trails: all / help / harm).

## 8. Speed + scale
- Measured 12/9 (G6): globe N=418 (1,048,344 squares), F=32: ~225k creatures at 91-93 steps/s, ledger error 0.
- Flat world 12/8: ~255k at 94-183 steps/s. Memory-bandwidth bound; adding the CPU would give <= ~10% (not worth it).

- IDEA (12/9, Owner asked about long runs + GPU cooling): the sim is memory-bandwidth bound, so a lower GPU
  power limit (Adrenalin Tuning, Owner's setting) should cost little speed -> TEST: G6 budget at 100% vs -15% power,
  compare steps/s + temperature -> OWNER DECLINED 12/9 (no GPU power tinkering, past bad experience; fan curve already set). Do not propose again. Viewer 'cool mode' (optional steps/s cap). AI frame generation: NOT wanted (it
  invents frames; also cannot apply to a tkinter/compute app).

## 9. Open items + housekeeping
- Low: gc.sun_K divides by zero when no square gets light.
- Proposed (spec v0.2.5, Owner decides): guard test that GpuGlobe never wraps CpuGlobe.
- Picture defaults: raise --cap (population pinned at 20,000 in the first pictures).
- Cleanup candidates (ask first): gpu/globe_geom.CC1.py, gpu/world_cpu.CC1.py, gpu/snap_world.SNAP1.py.
- 12/9 10:17 PM OWNER DECIDED: symbols smaller (radius factor 0.45 -> 0.20, start at 12 px squares; may change again) = P5e. -> BUILT + PROVEN 12/9 10:24 PM (Owner live test + commit pending).
- 12/9 10:17 PM OWNER DECIDED (his original vision): the world starts with the LOWEST possible number of creatures and
  grows naturally; cap up to ~450,000. Spec first: measure the smallest surviving n0 over seeds; memory + speed at 450k.
- Release: package as K1N-M3R3.exe (own driver profile in Adrenalin/NVIDIA/Intel apps; easier for users). -> options + plan in RELEASE-IDEAS.md
- Open decisions: Flow-Lenia research (mass conservation, nice-to-have); public release later (clean history,
  README); final project name.
- 12/9 10:46 PM OWNER DECIDED (population): world N=128; sun_total 4000 -> 6000 (measured ~391k natural, peak 406k, so FOOD not the 450k cap sets the size); STANDING: stay open to raising BOTH cap and sun as far as the hardware allows (no artificial size limit). Sun sweep N=128 2 days: 4000 261k, 6000 391k, 7000 455k, 8000 521k, 10000 643k (~65 per sun unit, err 0).
- 12/9 11:03 PM OWNER PRINCIPLE (viewer = the sim for users): the viewer is how the Owner, end users AND Claude use the sim, so it needs FULL CONTROL of the sim (pause/speed/start state now; later e.g. new world/reset, sun/cap/n0 settings at run time, save/load = v0.4). Owner live test V3E: works, 5 steps/s great; asked: START PAUSED (growth from 5 is over by step ~177 before he can press SPACE) -> V3F-PAUSED.
- 12/9 11:28 PM SPEC v0.3E viewer controls APPROVED (D1-D5 + Owner's D6: Windows-style menu bar with checkboxes mirroring every key, for less keyboard-confident users = accessibility). Jobs V3G1 rebuild path, V3G2 new-world panel, V3G3 menu bar.
- 12/10 2:50 AM OWNER DECIDED (credit): repo commit email = Owner's GitHub noreply (f712963 = first linked commit; GitHub now shows 'JaytheEternal and claude' on it; 'Sylas' was never a listed contributor). BEFORE PUBLIC RELEASE: create the GitHub Organization for the local team so the team gets credit (see RELEASE-IDEAS 2). Contributors sidebar: recheck later (may lag; private repo).
- 12/10 OWNER IDEA (agreed, LATER, after observing brain behaviour): View option to pick which ground layers show (food only / chemicals only / all); at full population food is grazed down (food-limited), so the ground looks all brown/blue.
- 12/10 OWNER RULE (housekeeping, 12/10 5:11 AM): periodic code tidy (old tests, dead code, stray copies) paired with the memory audit = one HOUSEKEEPING PASS at each version boundary; rule text in COMPACT-SUMMARY section 2. First pass: after v0.5 (includes the 'Cleanup candidates' line above).
- 12/10 5:15 AM DECIDED (Owner vote, Claude agreed): Qwen3.8 proof-writer rule RESUMES from V5D (saves Claude usage; independent writer catches brief blind spots). Claude keeps small run/smoke/picture scripts.
- 12/10 5:52 AM OWNER DECIDED D12 = A: rewind with brains uses at most 1 GB RAM (~500 steps at the Owner world; all 20 snapshots on small worlds). Owner confirmed the handbook = Claude-Handoffs/ENVIRONMENT-RUNBOOK-V2.md (section index in COMPACT-SUMMARY 6).
- 12/10 6:17 AM OWNER: Qwen3.8 stays the proof writer for now; Owner + Cloud Council will search for a smaller capable test writer (Claude does not spend usage on that search). Candidate needs: fits beside the sim in 16 GB VRAM with >= 32K context, tool calling via Claude Code (Read/Edit/Bash), writes ~150-line numpy/pytest-style Python from an API description without reading code, follows 'only this command'. Trial = rerun a past proof brief (V5D1-PROOF) + Claude's mutation check.
- 12/10 6:48 AM OWNER DECIDED (local-team workflow): FLIP THE ORDER (proof first, Qwen4 codes from the spec, Claude only reviews; trial on V5D3) + ONE WRAPPER command for the job ceremony + periodic honest 'how is the setup going' check. Owner: 'if you think THIS is bad, DSH was worse.' Test-writer BAKE-OFF next session (Qwen3.8 / Qwen3.5-9B / gemma-4-26B-A4B / Nemotron-3.5-Bolt-E4B Q8).
- 12/10 6:53 AM OWNER IDEA (agreed, PERMANENT workflow): the local team writes TOOLS for Claude (code-clean linter, memory linter, job wrapper) to remove variance; Claude speaks up when something is bothersome.
- 12/11 5:39 AM OWNER DECIDED: (1) gpt-oss-64k = SECOND spec reviewer for BIG/high-stakes specs only (Qwen4 stays the in-batch reviewer); tune gpt-oss's prompt step by step to cut false alarms (runbook sec 5). (2) BRAINS ON by default (impact study verdict runs/IMPACT-STUDY.md; viewer --brains default 1; recorder + timelapse keep default 0 = explicit control group). (3) BRAIN SIZE vs SPEED: find a healthy balance, LEANING TOWARD BRAIN SIZE (key feature) -> NEXT STUDY: H16 / H32 / H64 / H96-128 on the Owner world: steps/s + VRAM + do the impact-study separations hold (crowds, variety across seeds, behaviour drift). Brains H64 = ~85 steps/s vs ~410 without (5x). (4) TABLE ACCURACY is extremely important to the Owner: killed/stopped runs must have runs.csv rows (one-time allowance: Claude fixed the runner directly).
- 12/11 5:48 AM OPEN (product, small): with brains ON by default the --world cpu viewer runs ~0.7 steps/s at 11k creatures (GPU world ~85 steps/s at 320k). CPU world = fallback/reference path. Options for later: default brains 0 when --world cpu (+ a status hint), or a faster cpu brain path. Owner to decide.
- 12/11 5:55 AM OWNER DECIDED: CPU/GPU CO-DEVELOPMENT ENDS at v0.5. The CPU sim is FROZEN at its current features (v0.4 world + brains reference path) = the answer key for everything it already has; new features are GPU-only. Public release idea: the CPU sim ships separately as "K1N-M3R3-M1N1" (CPU-only users can extend it on stronger CPUs). Consequences: (1) keep the existing GPU==CPU exactness tests running for the frozen features; (2) new GPU features need OTHER proof anchors (energy ledger, bit-exact replay/save-resume, small-world brute-force numpy checks, planted bugs); (3) the open "--world cpu brains default" item -> M1N1 decides at release (likely brains 0 by default there). Pushed 77f1e47 = v0.5 shipped.
- 12/11 6:08 AM OPEN / LATER (gathered at the v0.5 housekeeping pass so none lives only in archive/): (1) viewer ground-layer view
  option; (2) the mouse-pointer question; (3) try computer-use screenshots at the next visual check; (4) GLM-4.7-Flash fit
  check on a REAL job (UD-Q4_K_XL 17.5 GB, experts partly in RAM, Unsloth's GLM tool-calling sampling; read its HF card
  first); (5) headless_gpu flaky ("symbols not drawn when zoomed") = burn-day fix; (6) brief_lint false positive on paths
  with a space ("DSH Outputs"); (7) scratchpad tools run_s0.py / render_run.py (pictures from saves) can be wiped:
  promote render_run into the repo or drop (the recorder replaced run_s0); (8) zoomed timelapse (square-level view) so
  the crowding difference shows in pictures; (9) M1N1 brains default for the cpu world.
- 12/11 6:55 AM OWNER DECIDED (housekeeping): (1) tidy table OK -> done (6 copies deleted, cpu-sim v0 + probe + budget_world + first handoff/plan
  moved to archive/v0.5-tidy/); the 2 unused-import fixes (viewer.py:824, world_cpu.py:4) = a small Qwen4 job later. (2) RULES ON
  TRIAL -> all four PERMANENT (stamp.py, Qwen3.8 proof writer, co-author line, junk-delete). (3) Watchdog vs "3 tries" collision:
  briefs add "Rerunning an unchanged test is not a try: if it fails only because the code breaks the spec, reply at once"
  (runbook sec 6 item 8, cross-window because the watchdog is). (4) PONDER NEXT SESSION (Owner): briefs/ grows forever
  (133 files) -> keep every detail but stop the bloat; Owner recalls DSH kept ~1,000 prompts archived in a compact format
  inside DSH without much space. Ideas to weigh: per-version zip/tar.xz of old briefs + an index (label -> file -> scorecard
  row), or one compressed JSONL per version; measure the actual sizes first.
- 12/11 1:43 PM OWNER: briefs/ bloat DECIDED = move, not compress: shipped versions -> archive/briefs/<version>/ (135 moved: v0.1-flat 29, v0.2-globe 21, v0.3 36, v0.4 5, v0.5 44), briefs/ keeps current work, briefs/INDEX.md generated by briefs/make_index.py (path | first line). Housekeeping recipe updated. Stale-summary check = warn-only git pre-commit hook (option A).
- 12/11 2:00 PM OWNER: made branch cpu-sim on GitHub (from main dea7f25) for K1N-M3R3:M1N1, the CPU sim release, moved there when ready. Note: main KEEPS the frozen CPU answer key files (GPU proofs compare against them); the cpu-sim branch later drops the GPU side. Claude never pushes to cpu-sim without an Owner OK.
- 12/11 2:02 PM OWNER: M1N1 (CPU sim) is a FINISHED PRODUCT for us and will very likely ship in its OWN repo, sooner than later (not today). Owner is open to its own repo; the cpu-sim branch is the staging area. When asked: plan = list the CPU-only files, test them standalone, then a new private repo (Owner creates it) with the history of just those files.
- 12/11 2:05 PM OWNER: created repo github.com/JaytheEternal/K1N-M3R3-M1N1 (private; anon check below). NO action yet: sim work first; the M1N1 move (5-step plan above) starts only on the Owner word.
- 12/11 2:08 PM IDEA (Owner, someday): local ORCHESTRATOR experiment. Today scripts/linters fill the rule-following part (book, lint, watchdog, retry ladder, freeze). Testable first slice = a local model TRIAGES finished runs (spec problem / code bug / thinking overflow / infra) graded against our labelled history (runs.csv + scorecard + NK-NOTES), scripts stay the guardrails.
- 12/11 7:43 PM OWNER: brain wiring = OPTION B, size-fair wiring as a world option (off by default), so Phase C compares brain sizes at the same starting loop gain.
- 12/11 8:18 PM OWNER (relaying the bot window): DeadLeagueBot v1.1 launches Sun 12/13 and comes FIRST: BOT holds the GPU booking through Sunday night; Kinmere loads no models unless the Owner says. Burn weekend: Kinmere may use Claude subagents (Owner OK; no-subagents rule lifted for this weekend); no NEW subagents past ~<n>% of the 5-hour bar; steady ~60-<n>% per 5-hour window.
- 12/11 8:20 PM OWNER: YES to short Kinmere GPU tests (<= ~5 min, no models) in BOT idle gaps: check studio_status = nothing loaded, book own line, run, release. Sim years wait until after Sunday. Owner relays a coordination note to the bot window.
- 12/11 8:31 PM BOT WINDOW (via Owner) AGREED: short Kinmere sim runs (no model, ~1-2 GB, <= 5 min) in BOT idle gaps with our 4 steps. Signal = BOT line in GPU-BOOKING.md says "idle until ~<time>"; NO note = WAIT (a batch may start any minute).
- 12/11 8:35 PM OWNER: YES, frozen globe_cpu.py may get the one-argument brain_gain pass-through (GlobeParams field + CpuBrains gain100) for size-fair wiring. Owner: GPU is free now, use it.
- 12/11 8:50 PM OWNER: FAIR code jobs via Claude SUBAGENTS (option 2), proof GPU check in a BOT idle gap. Claude gauges usage: 5-hour at <n>% (resets 12:30 AM) -> start AFTER the reset (75% rule, leave room for the bot window).
- 12/11 9:31 PM OWNER: M1N1 repo About filled by Claude (gh repo edit): description (CPU edition, cube-sphere globe, food fields, sun + seasons, optional evolving whole-number brains, Python + NumPy, no GPU) + 10 topics (artificial-life, alife, simulation, evolution, neuroevolution, agent-based-model, ecosystem-simulation, python, numpy, cube-sphere); still private, anon 404. FIRST M1N1 COMMIT = ALL OF US credited: author Jay; trailers Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com> + one Co-Authored-By line per local model whose code ships in M1N1 (roster from runs.csv + scorecard for the CPU-only files at move time; Qwen4 main coder, Qwen3.8 proofs, others); models without GitHub accounts show in the commit text, not in the Contributors box -> also a CREDITS section in the M1N1 README naming every model + role. Owner reviews the roster before the commit.
- 12/12 2:3x AM OWNER RULE: a BOT line saying 'IDLE since' / 'idle until' in GPU-BOOKING.md = GO for short Kinmere sim runs (check nothing loaded, book own line, run, release); do not wait for the line to vanish. FAIR (size-fair wiring, spec v0.6 F1) CLOSED on subagents: 19/19 planted bugs, suite 22/23 + flaky; awaiting Owner commit.
- 12/12 2:4x AM OWNER: local-team GitHub account github.com/teamsylas-local (Team Sylas, id 368143261) created for co-author credit. Trailer: Co-Authored-By: Team Sylas <368143261+teamsylas-local@users.noreply.github.com> (ID+login noreply = always linked to the account -> shows as co-author + in Contributors). Use on every commit holding local-team work; M1N1 first commit uses it in place of per-model trailers (model names + roles in the commit text and README CREDITS).
- 12/12 2:4x AM OWNER: FAIR commit stays Claude-only (local team did not touch it). Team Sylas trailer goes on the FIRST commit their hands touch = when the normal local workflow returns (Phase C or the next local FLIP job). Co-author part of the M1N1 credit plan = solved.
- 12/12 2:54 AM Phase C spec drafted: proofwork/spec-S1.txt. Awaiting Owner: D1 CPU guard (2 lines in frozen globe_cpu.py, recommend yes), D2 run plan (S1-H64, S1-H96, S0-H64 control, all brain_gain 90, seeds 1-3, ~105 min GPU), D3 workers (recommend local team when the GPU frees: first Team Sylas credit).
- 12/12 4:07 AM OWNER: D1-D3 OK as recommended: D1 YES (2-line CPU guard in globe_cpu.py), D2 full run plan (3 arms x 3 seeds, Sunday night / long BOT gaps), D3 local team (Qwen4 code, Qwen3.8 proof) when the GPU is free = first Team Sylas co-author credit on that commit. Briefs + batch prepared; runs only when the BOT line is gone (run-job refuses while it exists; model loads are not covered by the idle-gap rule).
- 12/12 4:09 AM OWNER: idle compaction OFF (user settings.json idleCompaction false); manual compaction summaries only.
- 12/12 4:24 AM OWNER: GPU PRIORITY = KINMERE FIRST, DeadLeagueBot second (bot in end phases, Kinmere starting). Bot reported released. Message sent to the DeadLeagueBot window: remove/IDLE its standing line, book only while a batch runs, wait while a Kinmere line exists; our plan = S1 spec review (~10 min) -> S1 code+proof batch (~30-60 min) -> Phase C sim runs (~105 min, all LLMs unloaded, Owner told first).
- 12/12 before 4:40 AM OWNER: build order = shared-tool specs now (T5 priority run-job, T2 brief_fix, T1 brief_make, T4 spec template) -> at ~5:35 AM S1 + tools spec reviews (one Qwen4 booking) -> local batch builds T5/T2/T1 -> S1 code+proof job (briefs made with the new tools) -> T3 test_check last -> memory rules in each window's revamp (plan to Owner first, archive not delete).
- 12/12 8:18 AM OWNER: find the Qwen4 CAP (context x parallel slots; 256K with 4-5 slots is fine if that is the cap), then the job runner (tool 5 follow-up) PICKS the load per job from the measured table: N independent parts + biggest part size -> e.g. 128K x 4 or 256K x 3. Owner names decisions/research; Claude specs + presses the button; scripts do the rest. Studio estimate (12/12): KV barely grows with slots (unified pool); 256K x 6 = 22.1 GB GPU = both cards full. Next after the 128K bench: 256K series (3/4/5/6) to find the cap.
- 12/12 8:47 AM OWNER (after Fraser Price video, 65 s highlight reel of many evolved universes): ADD colour-by-family (lineage hue drifting with mutation; render AND research tool) and make field depletion / dark cells readable; Owner design idea: WHITE background option (needs ink-style multiply blending; dark keeps additive glow) -> offer a toggle. Side experiment later: Qwen4 as local judge of run summaries (Fraser/ASAL-style). Universe search = possible phase after S1/S2.
- 12/12 9:14 AM IDEA (Fraser thread + video): brain-gated field writes = new brain outputs write-gate + aim (+ amount) replacing the fixed PP.wf16 fraction (GPU-only, spec + Owner OK first); also evolved sensing range, per-creature chemistry, moving 'sunlight' sources, live zoom viewer with ball shading. Owner decides order vs S1/S2.
- 12/12 9:25 AM OWNER OK ORDER: S1 (food slope sense) -> BRAIN-GATED FIELD WRITES (write gate + aim + amount as brain outputs, replacing fixed PP.wf16) = the phase right after S1 -> then REAL BONDING (section 3, B1-B7: true bonds, not Fraser-style sticking by closeness; Owner: 'we arent copy cats', see what small universes do with real bonds). Field writes = broadcast channel; bond messages B3 = private line between partners.
- 12/12 9:38 AM IDEAS from Fraser timelapse (Owner decides): EMERGENCE METRICS (family count, patch size, compressibility, trails; Qwen4 judge) - his open problem, fits our proof style; DISTURBANCE experiments (extinction button, replay before/after); PLATEAU detector (stop early); timelapse HUD line.
- 12/12 9:46 AM OWNER OK FEATURE: CONTROLLED EXTINCTION events - kill all but 1-5% of the population (survivors chosen how = spec decision: random / by region / by trait), replayable before/after from a save; pairs with emergence metrics + plateau detector. Plateaus are expected, not a failure.
- 12/12 10:52 AM IDEAS from Fraser original thread (Owner decides order; all after S1 -> field writes -> bonding): SHARING (energy passed along a bond; fits B-phase) and FIGHTING (take energy from a neighbour) as brain outputs; RANDOM-AGENT IMMIGRATION knob (spawn fresh random brains at a low rate; also a restart source after controlled extinctions); BANDING check (do bonded bodies grow differentiated rings? needs colour-by-family + bonds).
- 12/12 10:57 AM OWNER OK FEATURES (from Fraser original thread): FIGHTING, SHARING, PUSHING OTHERS as brain outputs ('realistic'); RANDOM NEW LIFE (immigration) OK only combined + controlled for research (knob, default off, rate logged; pairs with controlled extinctions). Owner on method: Fraser 'jumped the gun' adding many features at once -> hard to study; Kinmere = the opposite, STUDY AS WE BUILD (one change per phase, observe before the next). Order still: S1 -> field writes -> bonding -> these.
- 12/12 11:11 AM OWNER OK, LATE PHASE (with/after universe search): ALTERNATIVE CHEMISTRIES / 'life as it could be' (e.g. silicon-style life). Kinmere's core is abstract (energy in, harvest, pay, field channels as invented chemistry, death at 0); variants = rule-sets, not rewrites: energy from gradients (vents) not patches; slow/never-decaying chemistry (reef-builders); heavy slow long-lived bodies; death by damage not starvation. Needs emergence metrics first (no reference life to judge exotic worlds). Also the basis for hardware-friendly spinoffs.
- 12/12 3:50 PM TOOL IDEAS (from shared-tools build): brief_make kind 'extend' (add cases to an existing proof, bounded reading built in); code_lint rules for PowerShell 5.1 traps: $x.Split(' | ') splits per CHARACTER, @(@(a,b)) flattens a one-item list (use ,@(...)). + brief_lint rule (12/12 S1 slip): flag any read path outside the WorkDir (../ etc.) - the local agent cannot open it.
- 12/12 4:47 PM OWNER: rate the IMPACT of shared tools v2 (brief_make, brief_fix, test_check, run-job-priority, stop-job) at the next big sim milestone (time per job, briefs lint-clean first try, tests read via test_check, manual stops).
- 12/12 11:40 PM OWNER: size-fair wiring (brain_gain, spec v0.6 F1) OFF PERMANENTLY - all future runs gain 0; code kept dormant (removal only if the Owner asks). Next study = PHASE D (S1 at gain 0, see NK-NOTES).
- 12/13 12:50 AM OWNER LIKES (from Fraser's sim): POISON TRAILS - what a creature writes into the field can HARM others who absorb it. Not planned before: the 12/12 9:14 AM notes only record Fraser's per-particle CHEMISTRY (absorbing a channel gives +/- energy) as his design, and 'per-creature chemistry' sits in the 9:14 AM docket idea list. Kinmere today: every absorbed quantum is +energy (no harmful channel). Fits right AFTER brain-gated field writes (trails become deliberate) as a per-creature inherited chemistry sign/weight per channel (spec + Owner OK first; ledger stays exact if poison = energy destroyed and counted). Consult 2 lists creature interactions as the fastest engine of variety, so this is a strong candidate. Order vs bonding: Owner decides.
- 12/13 1:04 AM OWNER OK FEATURE: POISON TRAILS ('whether it helps or hurts isnt for us to decide, but it should definitely be a feature'): per-creature inherited chemistry decides whether absorbing a channel gives or DESTROYS energy (today every channel only helps). Claude Science design rules: making poison costs the maker; destroyed energy is a counted ledger term (error stays 0); keep it out of Phase D. Suggested order (Claude Science, Owner to confirm): poison -> brain-gated field writes -> bonding. Size: medium GPU-only job (new inherited genes in parts + mutation + saves + ledger term + proofs), not a one-liner.
- 12/13 2:25 AM FROM CLAUDE SCIENCE CODE REVIEW (Claude-checked, see NK-NOTES): world options brain_round (round-to-nearest brain activations), constant input slot (working biases), sense_shift (S1b as a setting), slot-0 noise size; ALWAYS-ON counter of births blocked by a full world (low-slot-first rule); FREE TAXIS TEST (no-brain world taxis_gain 0 vs 0.5, 3 seeds: is slope-following worth anything here?); competition test at BUILT-IN taxis push levels (1-10 output units), not full push; speed: think_all_pass runs every capacity slot (13-29% wasted at steady state); sun_K denom == 0 guard; field-overflow guard BEFORE poison/storage. GATE: brain-output features wait for 'brains demonstrably pay'; poison + resource patches can go in parallel.
- 12/15 7:20 AM OWNER IDEA (after the G1 capture, seed 2): once poison is established, REVISIT k 4096 as the standard chemistry strength. Context: k 4096 gives bigger, faster family swings (B share 0.53 -> 0.91 -> 0.46), not a steadier win; A-lovers hold out at the edges of the populated band. Not decided; revisit after poison.
