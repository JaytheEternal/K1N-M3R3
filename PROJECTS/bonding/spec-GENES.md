# GENES: part 1 of the bonding build

Claude, 12/26/2026, written before any code. The plan is `spec-BONDS.md` (draft 9). This page settles what it left open and gives the exact rules for the genes. Nothing here changes a rule or a bar of draft 9.

## Settled here
| Open point | Settled | Why |
|---|---|---|
| Number format | Whole number 0 to 65536 per gene, 65536 = 1.0, one u32 each | A 0.05 mutation is about 3277 steps, so nothing is rounded away |
| Mutation | Every birth, every gene: plus a normal draw of size 0.05, then cut to 0..65536 | The checking models did exactly this |
| Test gene | Gene 0 when the switch is on. It lowers the creature's **whole cost of the step** (living, moving, brain upkeep) by up to 10 % | "Living up to 10 % cheaper" then means what it says |
| Saved energy | The creature pays less and keeps the rest. The ledger counts what is paid, so it stays exact | Energy is never made |
| Child of a full parent | Single, and counted (part 3) | As the handoff asks |

## Rules
**G1. Ten genes.** Gene 0 = *stay* (or the test gene in stage 0a), gene 1 = *valve*, genes 2 to 9 idle. In stage 0a genes 1 to 9 are all idle.

**G2. Start values.** From the gene seed only: gene g of slot i = the low 16 bits of pcg(i ^ pcg(key ^ (6100 + g))), key = field_cpu.step_key(gene seed, 0). Evenly spread over 0..65535. The world's seed plays no part.

**G3. Birth.** Child gene g = parent gene g + ((gauss(parent slot, 6000 + 2g) x ms16) >> 16), cut to 0..65536, ms16 = 3277. Each gene has its own two random streams. The parent keeps its genes.

**G4. Second ancestor label** (*line*). A u32 per slot. At the end of each day every slot's label becomes its own slot number. A child copies its parent's label. The family label of today is untouched.

**G5. Test gene.** test16 = 0 is off, 6554 is 10 %. With cost = the full cost of the step: d = (gene 0 x test16) >> 16, cut = (cost x d) >> 16, the creature owes cost - cut. All in u64.

**G6. Off means unchanged.** No gene buffers are made, no kernel reads them, and saves have the same keys as today. With genes on and test16 = 0, creatures, field, brains, forests and pools stay identical to a world without genes: genes only ride along.

**G7. Save.** Four more keys, only when genes are on: `bgen` (living creatures in slot order, 10) uint32, `bline` (living) uint32, `bseed` int64, `bdial` = [ms16, test16] uint32. Load restores them. Some but not all keys present = refused.

**G8. Daily file.** Runs with genes write `NAME-genes-dDD.npz` at day 0 and at the end of every day, before the labels are reset: `slot`, `line`, `genes` (n, 10), `way` (0 to 4, as in `ways()`), `low` (1 = lowland), `day`, `t`. Living creatures only, in slot order. About 8 MB a day, never tracked in git.

## The reading (spec-BONDS "How a gene is read", exact)
For day d from 2 to 16, with A = the file of day d-1 and B = the file of day d:
1. Descendants of creature i of A = how many creatures of B carry label = slot of i.
2. Groups: creatures of A with the same label (they shared an ancestor one day earlier) **and** the same way of life in A.
3. In each group, take the group's mean off the gene (x) and off the descendants (y).
4. For each way of life and gene: num = sum of x times y, den = sum of x squared. Add num and den over the days. **Effect = num / den**, extra descendants a day for a gene of 1 against 0.

With k worlds, per way of life: gap = effect of the gene - mean effect of the idle genes, averaged over the worlds. sd = square root of the worlds' mean idle variance (n - 1). Bar = 3.5 x sd x sqrt((1 + 1 / number of idle genes) / k). With eight idle genes that is the 9/8 of the plan; stage 0a has nine idle genes, so 10/9. Plain gap = mean gene - mean of the idle genes' means on the last day, averaged over the worlds.

| Word | When |
|---|---|
| no test | under 4,000 creatures of that way of life on the last day, in any of the worlds |
| not settled | gap past the bar, plain gap points the other way |
| chosen / rejected | gap past the bar, plain gap points the same way |
| not shown | anything else |

With fewer than four worlds the words are "sign for" and "sign against". The plain gap is always printed beside the reading.

## Passes when
1. Genes off: 120 steps of a small world with the natural map equal a reference made by the code before the change, byte for byte. The older references still match.
2. Genes on, test gene off: the same reference again.
3. On a real starting world: 300 steps with the old code, the new code with genes off, and with genes on are the same.
4. Save and load, then going on, gives the same world, genes and labels as never stopping.
5. Births: a child's genes and label match a numpy recomputation from its parent.
6. Test gene: one step with it on and off differs only in energy, by exactly the cut of G5, and the ledger error is 0.
7. The report finds a planted advantage in made-up data, in both directions, and finds nothing in idle data.
8. Planted bugs are caught: mutation from the child's slot, one stream shared by all genes, label not copied, label reset skipped, cut added instead of taken off, genes of dead slots saved, groups without way of life, descendants not centred.

## Not in this part
Bonds, valves, the lowland against land reading of *stay* (stage 2), race kinds.
