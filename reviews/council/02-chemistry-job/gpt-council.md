# GPT-Council — Packet 02: What Is Chemistry For in Kinmere?

**Seat:** GPT-Council  
**Packet:** Council packet 02  
**Mode:** Independent blind review  
**Evidence boundary:** This review is based on `packet.md`, `KINMERE-DOCKET.md`, and `IDEA-bonds-eating.md` as supplied. I have not inspected Kinmere's source code, run data, field-update implementation, or the current Gate 0 / Gate 1 artifacts. Statements about mechanisms are therefore separated into packet facts, inferences, and questions requiring code or telemetry.

## Recommendation

**Keep the chemistry work, but redefine what it is meant to prove and narrow the force experiment. Do not make kin segregation the primary success criterion, and do not let a null result on kin segregation terminate the entire chemistry track.**

The attached plan describes at least three distinct layers that should not be conflated:

1. **The field is a public medium.** Mandatory writing leaves persistent or semi-persistent chemical traces in the world. Future brain-gated writing would make that broadcast more deliberate.
2. **The proposed inherited force gains are a fixed response to the public medium.** They create hard-wired chemotaxis or chemical avoidance: a heritable bias in how a creature moves along field gradients.
3. **Bonds create private, body-level interaction.** They connect parent and child, can move energy, carry partner-specific messages and senses, and eventually make a multicellular body. Bond messages are not the same thing as public field signals.

Poison adds another distinct layer: the metabolic meaning of absorbing a channel can differ by creature. Brains can later make use of field information contextually. None of these systems should be judged by whether it independently recreates the others.

---

# Part I — The strongest case against the current plan

## 1. The plan risks asking the force layer to do the bonds layer's job

The packet corrects a major assumption from the previous review: **Kinmere's intended route to bodies is real parent-child bonds, not sticking together because creatures happen to be close.** The bonds proposal is explicit about this distinction. B1 creates a clonal connection at birth; B2 provides a two-sided energy pore; B3 provides private messages; B4 gives partner-energy and net-flow senses; B5 allows release; B6 makes the bonds act as springs; B7 permits parasites rather than hard-coding cooperation.

That is a substantially different mechanism from chemical attraction.

A chemical-force experiment that produces dense clusters, high family segregation, or visually striking blobs has not demonstrated multicellularity. It may have produced a crowd, a feeding hotspot, or a lineage following its own trail. Conversely, a chemical system could be useful even if it never produces kin clusters, because its purpose may be to provide external signals, navigation cues, avoidance, or habitat information to individual creatures and later to bonded bodies.

The strongest criticism is therefore a category error: **the current proposed primary endpoint, family segregation, is inherited from the old framing in which chemistry was treated as the main route to kin structure. The attached plan says it is not.**

## 2. The force layer may duplicate or fight the brain's planned sensory control

The current chemistry definition adds an inherited force term to whatever already moves the creature: smell pull or brain push. In parallel, the docket plans a sense table that includes relative chemical slope, and Brain v2 has a 16-output design that includes movement push and field writing. The docket also records a proposal for neighbour density and neighbour-slope senses.

This creates a real architecture question:

- Is the inherited force gain meant to be an innate, always-on reflex?
- Is the brain meant to perceive the same gradient and decide whether to follow, ignore, or reverse it?
- Does the hard-wired force remain active when the brain is trying to move in another direction?
- Can the brain learn to suppress it, or is the force an external movement law that the brain cannot control?

Those are different designs. An always-on force can be useful as a simple inherited taxis primitive, but it can also become a second controller that masks what the brain has learned. If the brain already receives a relative-slope input and can output movement, the force layer needs a distinct, demonstrated purpose rather than being retained merely because it is another way to use chemistry.

There is a legitimate reason to test it before or separately from brains: it isolates a simple, heritable response to a public field. But the result should be treated as a baseline primitive, not automatically as a permanent movement system.

## 3. Mandatory writing guarantees deposition, not a useful signal

The packet clarifies that every living creature writes every step, spending about 1% of its energy and distributing that writing across four channels according to an inherited recipe. That is important: the field is not empty merely because a creature did not choose to write.

But it does not establish that the resulting trail is strong, local, persistent, or readable enough to influence movement.

The actual signal depends on facts not given in the packet:

- how much field quantity a creature deposits relative to the existing channel value;
- whether the write is deposited before or after that step's gradient is read;
- how the field diffuses, decays, saturates, or is replenished;
- how the gradient stencil behaves on the cube-sphere grid;
- whether a creature can read its own recent deposit;
- how quickly other creatures encounter and respond to the trail;
- whether background sources, especially food, forests, sunlight, and detritus, dominate the relevant channel gradients.

The 1% writing tax is not evidence that the field signal is either too weak or strong enough. It is a budget figure; the relevant quantity is the local, usable gradient at the point where a creature moves.

A mandatory trail can still be mere metabolic runoff. If the signal-to-background ratio is poor, the force layer may look ineffective for an implementation or scale reason. If a creature's own deposit dominates the local slope, the force may produce self-following or self-trapping rather than communication between creatures.

## 4. The proposed Gate 1 founder pair could pass for the wrong reason

Gate 1 uses two fixed founder types: A writes channel 2 and is attracted up channel 2; B writes channel 3 and is pushed down channel 2. Food and detritus gains are locked at zero, and several force strengths plus zero are tested.

This is a useful first proof-of-mechanism, but the proposed arrangement has an interpretive weakness: **A is attracted to a channel that A itself writes.** If A sorts or clumps, that may demonstrate self-trail feedback. It does not by itself demonstrate that one lineage's field acts as a useful public signal to another lineage.

B's response to channel 2 is more directly cross-lineage: B can respond to A's writing. But the test needs to distinguish that cross-lineage effect from A's self-attraction. A mixed A/B population alone cannot do that.

The Gate 1 test also uses one chosen pair of phenotypes and a small set of force strengths. A null result would be meaningful for that particular signal geometry and parameter range, but it should not be overstated as proof that no evolved force combination could work. Conversely, a positive sorting result should not be overstated as proof that a useful, stable, evolvable chemistry system exists.

## 5. Study A's primary endpoint is misaligned with chemistry's likely job

The proposed Study A has off / inherited-on / gains-scrambled-at-birth arms, six seeds, and a target of at least five of six seeds agreeing. The previous proposed primary measure was family segregation against a local null.

That is not the right primary endpoint for a field-response mechanic unless the explicit hypothesis is that chemical forces should cause kin to gather. The updated plan says bonds are the intended route to bodies. If chemical forces are for trail following, avoidance, territory, or sensing a public broadcast, family segregation can be absent while the mechanic is doing its job.

There is also a second problem: family segregation is not automatically evidence of chemical communication. Parent-child reproduction is local, so relatives can remain near one another without any chemical force. A local null is essential, but its exact construction matters. A global shuffle would destroy the spatial autocorrelation created by local reproduction and could make neutral birth clustering look like a chemical effect.

The scrambled arm is useful only if its semantics are precise. Does it randomize gains once at birth and then hold them for life? Does it break the association between gains and the parent's recipe? Does it preserve the overall gain distribution? These details determine what the arm controls.

## 6. Food and detritus can still turn the test into a smell re-run

Gate 1 correctly locks food and detritus gains to zero. Study A must do the same or include explicit food-only and detritus-only controls.

Turning the existing smell rule off is not enough if force gains are allowed to respond to channel 0. A positive channel-0 gain could recreate food-seeking by another route. The docket itself recognizes this issue indirectly by recording chemotactic-index measurements with smell-0 and smell-0.5 controls, plus channel-0 intake per creature-step.

The force study needs to distinguish:

- response to the food gradient;
- response to detritus;
- response to creature-written chemical signals;
- response to a shared environmental gradient;
- response to one's own recent trail.

Without that separation, an increase in crowding, clusters, or movement correlation could be a food-navigation effect rather than evidence for the intended field-coupling mechanism.

## 7. The order can silently combine several different experiments

The docket's current top-level order includes forests / moving food and an S1-versus-SCR brain study, then poison trails and a small on/off study, with Brain v2 being developed alongside the groundwork. Elsewhere it records the approved direction S1 → brain-gated field writing → real bonding, and a longer-term bonds → eating → stealing sequence. The current packet, meanwhile, describes inherited force gains and Gate 0 / Gate 1 as the chemistry path.

These may all be compatible, but the authoritative sequence is not obvious from the attachments. In particular, the force-gain layer is not clearly named in the docket's latest “ORDER NOW” list, while the docket separately contains a cheap taxis test and a Brain v2 relative-slope input.

That is a risk of duplicate work: the team may build inherited taxis, brain-controlled taxis, and brain-gated writing without a crisp statement of what each adds. It is also a risk of silently changing what “chemistry” means between specs.

## 8. Bonds introduce a physical interaction that the force design does not yet account for

The bonds proposal says bonds act like springs and can connect up to six neighbours. The chemistry force is described as being added to each creature's existing movement.

What happens when a creature is bonded?

- Does the chemical force act on each cell independently, stressing the spring bonds?
- Does it act on the body as a whole, with a combined force or a body-level response?
- Can two cells in the same body be pulled in opposite directions by different inherited gains?
- Can field gradients tear bodies apart, or does B5 release remain the only way to detach?
- Does a bonded body read a shared field signal, or does each cell respond separately?

None of these necessarily makes the design wrong. They are compatibility decisions that should be explicit before force chemistry is carried into the body phase. If the force layer is meant only for pre-bond creatures, say so; if it remains active in bodies, define and test the mechanics.

---

# Part II — My view and answers to the packet questions

## 1. Given that bonds are the kin route, is family segregation the right primary yardstick?

**No. Family segregation should be secondary, not primary.**

I would define chemistry's jobs as follows:

| Layer | What it does | What success should look like |
|---|---|---|
| Mandatory field writing | Leaves a public trace in the environment | A measurable, spatially structured field with known persistence and usable gradients |
| Inherited force gains | Gives creatures a heritable, hard-wired response to those gradients | Predictable movement toward or away from the intended channel gradient, beyond controls |
| Brain slope senses | Lets a brain use field information contextually | Brain outputs change in response to sensed gradients, and that response improves or changes behaviour in a measurable way |
| Brain-gated field writing | Lets a creature deliberately broadcast into the public field | Output choices alter the field in a repeatable way and affect other creatures' subsequent behaviour or environment |
| Poison traits | Makes absorption of a channel beneficial or harmful by inherited type | A measurable, ledger-correct metabolic interaction, with avoidance or niche effects only if creatures can sense/respond to it |
| Bond messages and pores | Provides private communication and energy exchange within a body | Partner-specific coordination, differentiation, sharing, policing, or parasite detection |

The inherited force gain's immediate job is **chemotaxis**: it makes the creature respond to a chemical gradient. Its ecological job could later be trail-following, avoidance, territorial separation, or habitat selection. It does not need to create kin clusters to be useful.

I would use three tiers of measures:

**Primary: field response and signal function.**

1. **Chemotactic index:** movement projected onto the local, normalized chemical-gradient direction, separated by channel and by gain sign. Report the force-attributable component where possible, not just raw velocity.
2. **Response above controls:** compare against force-off, food/detritus-only, and randomized/unlinked-gain controls. Include the docket's smell-0 and smell-0.5 controls where relevant so the force is not merely reproducing the current smell rule.
3. **Receiver response to another creature's field:** measure whether a non-writer or differently typed receiver changes its movement after encountering a source lineage's trail. This is stronger evidence of public signalling than a writer following its own deposit.
4. **Signal quality:** local gradient strength, signal-to-background ratio, spatial correlation length, and persistence/decay. These are diagnostics, not behavioural success by themselves.

**Secondary: ecological consequences.**

- channel-specific intake per creature-step;
- energy gained or lost and survival/reproduction consequences;
- whether responses persist across generations;
- whether lineages occupy different niches or avoid one another.

**Exploratory: spatial patterns.**

- family segregation against an appropriately spatially constrained null;
- cluster size and persistence;
- territory boundaries or trails;
- co-movement after accounting for common field forcing.

Family segregation remains worth recording. It is simply not the right single primary yardstick for a feature whose first job is to make creatures responsive to public chemical gradients.

## 2. If Study A finds no kin structure, should chemistry stop or wait until bonds exist?

**Neither automatically. A null result for kin structure should not stop chemistry.** It answers the wrong question.

Chemistry is not a prerequisite for B1 parent-child bonds. The bonds plan can connect parent and child at birth without chemical attraction. The pore, partner senses, messages, spring mechanics, and release tools provide a separate route to body formation.

I would call public-field chemistry a **complement to bonds**, not a prerequisite. It can influence where bodies live, what they encounter, how they interact with resources and hazards, and how they communicate with the outside world. Bonds handle internal body-level coupling and private partner communication.

There are three distinct outcomes:

- **No kin segregation, but clear gradient response:** chemistry may be working exactly as a taxis or environmental-response layer. Continue only if that behaviour is useful to the project's goals.
- **No kin segregation and no reliable gradient response despite a verified usable signal:** the inherited force layer has failed its own purpose. Stop or defer that force implementation; do not declare all chemistry useless.
- **No force-mediated response before bonds, but a later hypothesis predicts that bonded bodies will use public fields differently:** defer that specific interaction test until bonds exist. Do not retroactively treat an untested bond-dependent hypothesis as evidence that the current force layer works.

The stop rule should attach to a named mechanism, not to the broad word “chemistry.” If inherited gradient force is optional and does not produce a worthwhile effect, it can be removed from the roadmap while retaining field writing, brain sensing, brain-gated writing, poison, and bonds as separate candidate mechanisms.

## 3. Does the whole plan suggest a different order?

I would keep the current philosophy of changing one layer at a time, but make the order and decision gates explicit. My preferred order is:

### Step 0 — Resolve the design map and validate the existing field

Before more feature work, make one small authoritative diagram/table that distinguishes:

- mandatory writing today;
- future brain-gated public writing;
- inherited force gains / taxis;
- brain sensory access to channel slopes;
- poison absorption signs;
- private bond messages and energy flow.

Document the four channel roles and the actual field update order, diffusion/decay, and gradient calculation. Confirm whether the docket's `taxis_gain` test is the same mechanic as the packet's inherited per-channel gains or a separate, simpler taxis setting.

### Step 1 — Finish the cheap force proof, but make it diagnostic

Gate 0's unit proof is necessary. Gate 1 should establish that a known, externally generated or creature-generated gradient produces the expected movement response at realistic field strengths and without numerical pathologies.

I would keep the fixed-phenotype check, but add enough controls to distinguish self-trail effects from cross-creature response. More detail appears in section 4.

If that small test shows no meaningful response because the field signal is below the gradient resolution, diagnose the signal first. Do not run a six-seed evolutionary study against a signal that the force cannot physically read.

### Step 2 — Complete the food/forest and S1 groundwork as planned

The docket's forest study with S1 versus SCR is relevant because it tests whether the brain can use food-slope information in a moving, richer environment. Keep that separate from inherited chemical taxis.

The two questions should not be merged:

- Can a brain use a food gradient as a sense?
- Does an inherited force gain produce a useful hard-wired response to a chemical gradient?

The docket's chemotactic-index and channel-0-intake measurements are useful groundwork for this separation.

### Step 3 — Decide whether inherited taxis deserves a full Study A

Proceed to Study A only if Gate 1 demonstrates the intended field response at plausible signal strengths and the team has decided that a fixed heritable reflex adds something the brain-sense pathway does not already provide.

If it proceeds, use off / inherited-on / randomized-or-unlinked-gain arms, six paired seeds, and pre-registered effect sizes. Keep food and detritus gains at zero for the social-chemical test, or add explicit food-only controls. Make chemotactic response the primary endpoint; family structure is secondary.

### Step 4 — Brain v2 and brain-gated writing

The docket already has a Brain v2 draft with relative-slope senses and output slots for field writing, bonds, and messages. I would preserve that direction. Brain-gated writing is the transition from mandatory passive trails toward intentional public broadcast: the brain decides whether, where, and how much to write.

The field-writing layer should be studied independently before it is combined with poison and bonds. That will let the team ask whether one creature's chosen output creates a signal another creature can actually use.

### Step 5 — Poison: choose the order based on the question

There are two defensible orders, with different risks:

- **Poison before brain-gated writing** (close to the docket's current top-level order): tests the metabolic consequences of inherited absorption signs against the mandatory trails that already exist. This is a useful, relatively contained ecology experiment, but it does not by itself test deliberate signalling or learned avoidance.
- **Poison after brain-gated writing:** tests whether deliberate public signals can become helpful or harmful to other creatures and whether brains evolve to exploit or avoid them. This is more behaviourally rich and more interpretable as signalling, but it delays the simpler metabolic-mechanic test and adds brain-output complexity.

I slightly prefer a small poison-on/off metabolism test before or independently of brain-gated writing **only if it is explicitly framed as a passive-trail metabolic test**. If the intended claim is “creatures evolve to use poison trails as signals,” wait until the writing and sensing mechanisms exist.

### Step 6 — Bonds, then eating, then stealing

The docket's long-term order — brains → bonds B1-B7 → eating B8 → stealing B9 — is sensible because B2-B5 rely on controls, senses, messages, or release decisions that are naturally provided by brains. B1 alone could be prototyped earlier with plain genes, as the bonds document permits, but building the full body system before the brain design risks throwaway placeholder control logic.

Do not combine the first bond study with poison, eating, and stealing. B8 and B9 are additional selective pressures and should remain separate, toggleable layers.

### What each alternative order risks

| Alternative | What it could teach | Main risk |
|---|---|---|
| Bonds before chemistry | Whether bodies form and function without public chemical interaction | Body density and bond mechanics change local fields, making later chemistry harder to isolate; full B2-B5 need brain or placeholder controls |
| Chemistry forces before brains | Whether a simple inherited reflex responds to gradients | It may be redundant with brain sensing or dominate the brain's movement decisions |
| Brains before inherited forces | Whether flexible brains can learn to use chemical senses | The effect of a simple taxis reflex is no longer isolated; learning and chemistry become confounded |
| Poison before brain-gated writing | Whether mandatory trails have metabolic consequences | Toxicity may be passive and not amount to purposeful signal use or avoidance |
| Brain-gated writing before poison | Whether deliberate public broadcasts can affect receivers | Requires the brain output path first and may delay a simpler metabolism test |

## 4. With mandatory writing, what false structure can forces create, and which controls catch it?

The following failure modes need distinct controls. No single arm catches all of them.

| False appearance | Why it happens | Control or diagnostic needed | Is it caught by the current Gate 1 / Study A? |
|---|---|---|---|
| **Self-trail attraction** | A creature writes a channel and its own inherited gain pulls it toward that channel's gradient | A-only and B-only runs; compare mixed A/B; a no-deposition control that retains the same 1% energy tax; optionally test a delayed or leave-one-out field read | **Not explicitly.** A is designed to write and follow channel 2, so this is a live confound. |
| **Self-trapping / path looping** | The creature repeatedly encounters its own recent trail and circles, stalls, or returns to a previous location | Single-creature or very-low-density trajectory test; vary write/read order or exclude the creature's newest deposit in a diagnostic build | **Not explicitly.** A successful A cluster could be self-feedback rather than group behaviour. |
| **Food-shadow clumps** | Channel-0 taxis recreates smell/foraging; channel-1 taxis may respond to detritus | Lock gains 0 and 1 to zero in the social-chemistry experiment; add separate food-only / detritus-only arms; retain smell-0 and smell-0.5 controls where relevant | **Gate 1 catches this** by locking food/detritus gains. Study A does so only if its still-unspecified rules copy that control. |
| **Shared-gradient co-movement** | Nearby creatures experience similar field slopes and move in similar directions without responding to one another | Residualize velocity correlation against predicted movement from the local field gradient; compare receivers with and without a source lineage | **No.** A raw co-movement measure would be insufficient. |
| **Birth-proximity kin clustering** | Parent and offspring remain near one another because of local reproduction, even with no chemistry | Paired force-off controls; spatially constrained lineage null preserving local birth autocorrelation; compare change from the matched baseline | **Partly.** Paired seeds help, but a global shuffle is not an adequate null. The exact “local null” must be specified. |
| **Forest / sun / detritus structure** | Environmental sources create gradients and patches independently of creature communication | Use channel-specific controls; record field source contributions and local signal-to-background ratios; separate channel 0/1 from channels 2/3 | **Partly.** Gate 1 locks 0/1; it does not establish that channels 2/3 are strong or distinguishable from all other field effects. |
| **Hotspot / density effects** | Crowding and cluster metrics rise because population or resource distribution differs between arms | Report population and density over time; compare at matched density or use density-conditioned statistics | **Not clearly.** The packet does not specify density adjustment in Study A. |
| **Transient flicker** | Brief density spikes cross a cluster threshold and look like stable structures in a snapshot | Sample through time; report cluster lifetime, persistence, and seed-level trajectories | **Not specified.** A timelapse helps visually but needs quantitative temporal measures. |

A practical minimum for Gate 1 is to run A alone, B alone, and A+B under the same controlled gradient regime, with k=0 baselines. A+B can show sorting; A alone shows whether A self-attracts without another lineage; B alone checks its response when the intended channel source is absent. If A alone forms the same apparent structure as A+B, the mixed run has not demonstrated a social interaction.

I would also make the read/write timing explicit. If a creature reads a field that already includes its own current-step deposit, the mechanic is different from reading the field as it existed before the creature wrote. Even if same-step writes are not visible until the next step, a creature may still follow its own previous-step trail. That is not necessarily a bug; it is a mechanism that must be identified and measured.

The scrambled-gain arm is valuable for asking whether **heritable alignment** matters. It does not by itself remove self-trails, common environmental gradients, or food-channel taxis. Define exactly what is scrambled and preserve the relevant gain distribution so the arm answers one clear question.

## 5. What in the attached plan conflicts with chemistry as designed, or risks wasted work?

### A. The current docket needs one authoritative place for the inherited force layer

The packet says inherited per-channel force gains are the current chemistry design and Gate 0 / Gate 1 are underway. The docket's latest “ORDER NOW” summary lists forests / S1 study, poison trails, and Brain v2 groundwork. Elsewhere the docket records a taxis-gain test, relative-slope senses, brain-gated field writes, and then bonding.

I cannot tell from the documents whether the docket's `taxis_gain` probe is the same mechanism as the packet's inherited `int8` per-channel gains multiplied by slope and k. If it is the same, the docket should name and track it as such. If it is different, the team risks building two taxis systems without an explicit reason.

### B. The force and brain-sense paths need separate contracts

The docket's Brain v2 draft includes relative-slope senses. The force design adds gradient-driven movement independent of the brain. The code/spec should say whether the force is:

- a permanent inherited reflex;
- a temporary pre-brain baseline;
- an optional world setting;
- or a force that the brain can modulate or suppress.

Without that decision, the feature risks being an unexplained extra movement term that makes later brain results difficult to interpret.

### C. Public field writing and private bond messages should remain distinct

The docket already captures a useful conceptual split: field writes are a broadcast channel; B3 bond messages are private communication between partners. Preserve that distinction in the UI, metrics, and specs. A bonded body may use both, but one should not be treated as a substitute for the other.

### D. Force interaction with bonded bodies is unspecified

Before the force layer is carried into B6 spring bodies, decide whether forces act per cell or per body. Per-cell forces can create internal tension; body-level forces produce coherent movement but may erase cell-specific taxis. Either may be interesting, but it is a design decision, not an implementation detail.

### E. Do not let poison become an unmeasured extra energy path

The docket already notes the need for exact energy accounting and a destroyed-energy ledger term. The bonds document separately describes downhill energy flow through pores, uphill pumping costs, and non-100%-efficient bites that return energy to detritus. Each layer changes the energy ledger. Keep poison, bonds, and eating separately toggleable and prove each ledger term independently before combining them.

The docket also records a creature-energy overflow issue in small worlds and an energy-cap/spill decision. Any new absorption-destruction or sharing mechanic should be tested against those small-world cases, not only the Owner's larger world.

### F. Do not build eating and stealing as part of the chemistry milestone

B8 predation and B9 trait stealing are explicitly later layers. They introduce new population dynamics, energy pathways, and evolutionary opportunities. They are not needed to determine whether public fields and inherited taxis work. Keep them deferred and testable independently.

### G. Avoid adding more sensory dimensions just because they are available

The docket proposes neighbour density and neighbour-slope senses as a short route to flocking or crowd avoidance without bonds. That may be worthwhile, but it is another mechanism. Do not add it to the same study as chemical gradients, poison, bonds, or brain-gated field writing. Otherwise, a positive result will be difficult to attribute to a particular decision input.

---

# Part III — Revised gates and stop rules

I would keep the staged structure but change what each gate proves.

## Gate 0 — Implementation correctness

Prove the force calculation, direction/sign conventions, cube-sphere edge handling, speed cap, movement-cost calculation, deterministic replay, and unchanged k=0 behavior. The exact energy ledger should remain zero-error. This is a correctness gate, not evidence of useful chemistry.

## Gate 1 — Physical and behavioural proof of a usable gradient response

Use controlled fields and fixed phenotypes. Demonstrate:

- positive and negative gains move in the expected directions;
- flat gradients create no chemical movement contribution;
- k=0 reproduces today's movement;
- food and detritus gains are zero for the non-food signal test;
- signal gradients are measurable at realistic field magnitudes;
- A-only / B-only / A+B runs separate self-trail response from cross-type response;
- force does not create immediate single-cell pile-ups, unbounded speed, or unexplained energy changes.

A Gate 1 failure should be diagnosed. If the field signal is absent or below resolution, that is a field-strength / field-dynamics problem. If the signal is clear but the movement contribution is wrong, that is an implementation or sign problem. If the chosen A/B pair fails while the force calculation is correct, that only rejects that particular phenotype setup. It should not automatically be reported as proof that every possible evolved force combination is impossible.

## Study A — Evolutionary test of inherited taxis

Only run this after Gate 1 proves the mechanism is physically readable and the Owner decides the inherited force adds value beyond brain slope sensing.

- Arms: off / inherited-on / explicitly defined randomized-or-unlinked-gain control.
- Seeds: retain the six-seed paired design if that is the practical budget.
- Primary endpoint: a pre-registered, minimum-effect chemotactic response to the intended non-food channels, plus evidence that the response is tied to the relevant field source rather than only the creature's own trail.
- Secondary endpoints: channel-specific intake and energy consequences, lineage distribution of gains, family segregation, clusters, and persistence.
- Controls: channel 0/1 gains locked to zero or a separate food-only arm; smell controls where relevant; spatially constrained lineage null; density reporting.
- Scrambled arm: define whether gains are randomized once at birth, shuffled among individuals, or unlinked from write recipes, and preserve the marginal gain distribution.

“Five of six seeds” can remain a reproducibility rule, but it is not a substitute for defining a minimum effect size. Report paired effect sizes and uncertainty, not only a binary pass/fail count.

## Stop rule

I would replace “no kin structure → chemistry stops” with:

1. **No kin structure:** does not stop chemistry. It only says the tested mechanism did not create the target lineage pattern.
2. **No meaningful chemotactic response after a fair Gate 1 and one pre-registered calibration:** stop or defer the inherited force layer, unless a specific, testable later interaction (for example, a bonded-body response) justifies a separate future test.
3. **Clear taxis but no useful ecological benefit:** decide whether the added reflex is worth its complexity. A measurable movement response alone is not automatically a worthwhile feature.
4. **Field writing, brain sensing, poison, and bonds:** each gets its own hypothesis and gate. A null result for one does not terminate the others.

This protects the project from two opposite mistakes: keeping a weak force feature alive because it makes attractive pictures, and discarding the whole public-field system because it did not create kin segregation before bonds existed.

---

# Final verdict

**I support chemistry as a public environmental interaction layer, but I do not support family segregation as its primary success criterion.**

Mandatory writing means creatures already leave trails. Inherited force gains can make those trails affect movement. Brain slope senses can later make that response conditional and flexible. Brain-gated writing can turn passive trails into deliberate broadcasts. Poison can make a channel metabolically helpful or harmful. Bonds provide a separate private and physical route to multicellular bodies.

Those are complementary capabilities, not competing definitions of the same phenomenon.

My preferred practical move is a small, diagnostic Gate 1 with explicit self-trail and cross-lineage controls, followed by a decision about whether inherited taxis deserves a full evolutionary study. Continue the brain-sense and brain-gated-writing work on its own schedule. Keep bonds after the brain design for the full B1-B7 system, while allowing a small B1-only prototype if it answers a specific question cheaply.

**The result I would most want to see is not a high family-segregation score. It is one creature leaving a measurable chemical trail, a different creature detecting that trail, and the second creature changing its behaviour in a predictable, reproducible way — with controls showing that the result is not merely food attraction, shared environmental forcing, or the first creature following its own deposit.**

That would establish that Kinmere's chemistry is doing a real job. Whether it later contributes to bonded bodies is a separate and exciting question.

---

## Questions for Claude-Project before the next spec

1. Is the docket's `taxis_gain` probe the same mechanic as the inherited per-channel `int8` force gains in this packet? If not, what is the precise distinction?
2. What are the exact write/read update order, field diffusion/decay rules, gradient stencil, and channel-2/3 background sources?
3. Can Gate 1 run A-only, B-only, and A+B conditions to separate self-trail attraction from cross-lineage response?
4. Does Study A lock channel 0 and 1 gains to zero, and what exactly does “gains scrambled at birth” preserve or break?
5. Is the inherited force a permanent reflex alongside the brain, a pre-brain experiment, or an optional world setting the brain can suppress?
6. When B6 bonds exist, will chemical force act on each cell independently or on the bonded body as a whole?
7. Which order is authoritative now: the docket's current top-level sequence, the S1 → brain-gated field writes → bonds decision, and the packet's Gate 0 / Gate 1 inherited-force sequence? Please record one explicit order and mark superseded alternatives.
