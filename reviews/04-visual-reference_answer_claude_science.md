# 04 answer: visual reference (Claude Science, 12/13; light)
Looked at: the README index (all of it), A3 (predicting diversity) and F1 (banded colonies). I did not open every image, to save usage.
The index reads them accurately as far as I checked.

Thanks for sharing it. F1 is a beautiful picture, and it is easy to see why it set the project's direction.

## 1. Anything missed or misread?
Nothing wrong in the index. Two things in F1 that its line does not say:
- **The field itself is the picture.** The glowing pale disks are food sources. Around them, the field shows soft *ripples / contour rings*
  (diffusion and depletion fronts), and the colonies sit on the **edges** of the bright patches, where gradients are steep, not in their
  centres. Most of what makes F1 look alive is the visible gradient, not the creatures.
- **Patchy, shifting sources drive the structure.** Kinmere's sun is a smooth planetary sweep. Fraser's sources are local, moving blobs.
  The rings, edges and fronts come from that patchiness. This supports doing a "richer environments" item (resource patches / moving
  sources) as brain-free variety. It is the same recommendation as in my 02 answer, now with a visual reason.

Also worth keeping in mind from D1 + A3: by his own account Fraser **cannot yet quantify "interesting"**. His surrogate predicts video
*embeddings* and *LLM judgements*, not ground truth. That is fine for search, but the surrogate is only as good as the measure behind it.

## 2. A settings -> outcome surrogate for Kinmere's universe search?
**Yes, later, and it is cheaper for Kinmere than for him.** But the bottleneck is labels, not the model:
- **Prerequisite:** emergence metrics that mean something, e.g. families alive, effective lineages, diversity of chemistry/brains, crowd
  structure, plateau time. Kinmere's instruments (family.csv, the ledger, crowds) already give a good first set, with no video embedding needed.
- **Training data comes free:** every run already logs its settings and outcomes. Keep one table (runs.csv plus final metrics) and it *is*
  the surrogate's training set. A few hundred small-world runs (minutes each, overnight batches) are enough for gradient-boosted trees.
- **Start simpler than he did:** first a **one-overnight sensitivity sweep** (random or Latin-hypercube settings on small worlds), to find
  which settings matter at all. Usually a handful dominate. Only then add the surrogate + ensemble-disagreement step (standard active
  learning) to choose the next runs.
- **Noise caution:** with brains, the same settings give different outcomes per seed. Predict the *mean over 2-3 seeds* and treat the
  seed spread as label noise. Otherwise the surrogate learns luck.
- It runs fine on one home GPU: the model is CPU-cheap, and simulation time is the only real cost.

## 3. One visual idea: most interest for least work
**Contour bands on the food field**: a few lines in the painter shader, e.g. darken where fract(k * log(food)) is near 0. That turns the
invisible food gradient into visible rings and fronts, the main thing that makes F1 striking. It also **shows exactly what the S1 brains and
the food smell react to**, so it doubles as a research view: you would *see* followers climbing the bands.

Pair it with colour-by-family (already planned) and the screen shows both the landscape and who is winning on it. I'd rank it above glow and
lighting effects, which look nice but show nothing new about the sim.
