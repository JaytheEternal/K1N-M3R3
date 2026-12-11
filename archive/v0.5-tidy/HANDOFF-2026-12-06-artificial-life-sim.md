# Artificial Life Evolution Sim — Project Handoff

Prepared December 6, 2026 · Status: planning (initial research starts December 7)

## 1. Summary

The project is a GPU-accelerated artificial life simulation in which large numbers of simple agents, each controlled by a small randomly mutated neural network, compete for energy in a shared environment. There is no training and no fitness function. Agents that run out of energy die, and agents that gather enough energy reproduce with mutation, so natural selection does the work.

It was inspired by a demo called Neural-Kimchi. Our version aims to run on a single consumer GPU and to be more complex in two ways: richer environmental variables (terrain, hazards, multiple resources) and parent-child bonding between cells, to encourage true multicellular organisms.

## 2. Inspiration: Neural-Kimchi

Neural-Kimchi is a simulation posted on X by Fraser Price (@fraserpricee). Everything below comes from his public posts and thread, not from code, since we found no public release.

- **The world is a "field"**: a grid (1000×1000 with 32 values per cell) that carries both information and energy. Background energy ("sunlight") is injected from random, shifting sources.
- **Agents are particles** with continuous positions. Each has an energy level and its own untrained, randomly mutated neural network (about 10k parameters at the 400k-particle scale; his later run used 3 million particles).
- **Particles never interact directly.** They read the field, absorb from it, and write back to it.
- **"Chemistry"** is a mutated per-particle rule for what absorbing the field does to you (gain or lose energy, push or pull velocity). What helps one particle can harm another, which creates tradeoffs.
- **Everything costs energy; zero energy means death.** Reproduction copies a particle with mutation.
- **Observed results** include swirling, organism-like clusters and membrane-like rings, which he frames as emergent natural selection.

He has said he will not open-source a state-of-the-art evolution sim until he is sure it is safe, so we are not waiting for a release. Our plan is to build our own, optimized for our hardware.

## 3. Goals and differentiators

1. A working evolution sim on one consumer GPU (target hardware: 16 GB VRAM, 16 GB system RAM).
2. **Richer environments.** In Neural-Kimchi the main pressure is energy scarcity plus other agents. Critics in his replies pointed out that selection can only produce adaptations to pressures that exist. More niches should mean more varied outcomes.
3. **True multicellularity.** Parent-child bonding gives groups genetic relatedness, which is what lets cooperation evolve instead of being exploited by cheaters.

## 4. Core design (planned)

- **Field:** a grid of values that carries energy and signals, with drifting energy sources.
- **Agents:** each has position, velocity, energy, a small neural network, and a mutated chemistry rule.
- **Rules:** everything costs energy, including existing, moving, and thinking. Zero energy means death.
- **Reproduction:** an agent that gathers enough energy divides, and the child inherits the parent's network and rules with random mutation.
- **Indirect interaction:** agents affect each other through the field, not by direct contact (as in Neural-Kimchi).

## 5. Planned additions

### Environmental variables (the main focus)

In rough order of how much they should diversify evolution:

- Barriers or walls that shape movement and create isolated regions where populations can diverge
- Multiple resource types or patches, so there is more than one way to make a living
- Movement-cost zones (thick or thin medium), trading speed against energy
- Hazard zones that drain energy
- Change over time, such as seasons or drifting hazards

Two cautions: agents must be able to sense a variable, or it is just random death with no possible adaptation; and variables should be added one at a time, because too many at once makes results hard to interpret and harsh settings can cause extinction.

### Multicellularity

- **Parent-child bonding** so offspring can remain attached to parents.
- **Shared energy across bonds**, so cooperation pays. Watch for cheaters (cells that take without giving).
- **Signaling channels** through the field, which differentiation (cells specializing) likely needs.
- **Open design choice:** whether absorbing another group transfers its learned behavior, or whether inheritance happens only at division (simpler default).

### Other mechanics under consideration

- Energy cost that scales with brain size, so complexity must earn its keep
- Nutrient recycling: dead particles release energy back into the field
- Predation: taking energy from other agents
- A heritable mutation rate
- Limited lifespan to keep lineages turning over

## 6. Build approach

The project will be built in small stages, each tested before the next, never as one large generated program. A suggested order:

1. **Field only:** a grid with drifting energy sources, viewable on screen.
2. **Particles with energy:** they move, absorb from the field, and die at zero energy.
3. **Per-particle mutated chemistry rules,** without neural networks yet.
4. **Reproduction with mutation,** where organism-like patterns should begin to appear.
5. **Tiny neural networks and the GPU port,** only once the earlier stages work.

Then environmental variables and bonding are added one at a time. A first CPU or Python version is preferred, with the GPU port as a separate later job.

**Metrics should be built early:** population, number of distinct lineages, average bonded-group size, and energy flow, plus snapshot save and load so a bad tweak can be rolled back. Without numbers, "interesting" is hard to tell apart from noise.

## 7. Feasibility notes

These are estimates, not measurements. Neural-Kimchi's full scale (millions of particles, tens of billions of total parameters) will not fit in 16 GB of VRAM at normal precision. A scaled-down version (tens of thousands of particles, small networks, a few hundred cells per grid side) is realistic. AMD GPUs add some friction for machine learning tooling, so the first working version should not depend on GPU-specific libraries.

## 8. Safety note

The sim is safe by design when agents are only numbers acting inside a simulated grid with fixed rules. The one rule to keep: agent outputs must never be executed as code or passed to a network, file system, or shell. Neural-Kimchi's creator argues that self-replicating multi-agent systems are an underrated existential risk. His simulation results are real, but the step from a closed sim to harm in the real world is not demonstrated in his thread. The 2026 sandbox-escape incidents reported at several AI labs involved LLM agents with tool access exploiting real software vulnerabilities, which is a different category from an evolving sim in a closed grid.

## 9. Open questions

- Exact field size, particle count, and network size for the first target
- How cells decide to bond, and how bonds break
- Whether to include predation and signaling from the start
- How to visualize bonded organisms clearly

## 10. References and similar projects

- Neural-Kimchi: X posts by @fraserpricee (example post: https://x.com/fraserpricee/status/2127126867270619392)
- Particle Life (hunar4321): a simple, beginner-friendly particle sim
- neuroparticles2 (xcontcom): particles with cellular automata that evolve through genetic algorithms
- Particle Lenia and Lenia: continuous artificial life systems
- ALIEN: a polished artificial life tool, but written in CUDA, so NVIDIA-only
