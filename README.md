Kinmere
ROUGH DRAFT (12/13). Check run commands and numbers before the repo goes public.

Kinmere is an artificial-life evolution sim for one consumer GPU. Hundreds of thousands of small creatures live on a globe under a moving sun: they eat the food the sunlight grows, move, split in two, mutate, and die. Every creature carries a tiny brain (a small recurrent neural network) that is passed on and mutated at each split, so behaviour evolves along with the body. Inspired by Fraser Price's Neural Kimchi; written from scratch.

What makes it different
Whole-number physics. Energy is integers on the GPU, so it is conserved exactly: food eaten, energy spent and energy left always add up to the same total.
Bit-for-bit replays. Same seed and settings, same world, every run. Randomness comes from a hash of (seed, step, creature), never from a clock.
The GPU matches a CPU answer key. Each GPU pass has a plain numpy version and tests that require both to give identical numbers.
Built to run on one home PC. Target: a 16 GB consumer GPU (developed on an RX 7800 XT) through WebGPU, so it runs on AMD, NVIDIA and Intel alike.
How it works (one step)
Sun: light falls on the half of the globe facing the sun and grows food in the field under it.
Senses: each creature reads its surroundings (food, smell, light, its own energy) into its brain's inputs.
Brain: the network turns senses + memory into a move.
Eat, move, split, die: creatures take food from their square, pay energy to live and move, split when they have enough energy (the child gets a mutated copy of the brain), and die when energy runs out.
Field: food spreads and decays; dead creatures leave detritus.
Coming next: forests (a slow living layer that banks sunlight and drops fruit) and brain v2.

Requirements
Python 3.12+ with numpy and wgpu (wgpu-py, tested with 0.33). The GPU must support the WebGPU feature shader-int64 (recent AMD and NVIDIA drivers do).
pip install numpy wgpu
Running it
From the gpu/ folder:

python viewer.py                     # live viewer, GPU world with brains (default)

python viewer.py --brains 0          # the same world with no brains (the control group)

python viewer.py --N 64 --seed 7     # a bigger globe, another seed

python viewer.py --help              # every setting

Long headless runs (logs + saves) use baseline_run.py:


python baseline_run.py --N 32 --brains 1 --name myrun

python baseline_run.py --resume <save file>

Checking it

cd gpu

python run_checks.py          # the whole test suite; every test prints its own OK line

Layout

folder	what is in it

gpu/	the sim: WGSL shaders, GPU drivers, the CPU answer key, the viewer, tests

tools/	project helpers
runs/, research/, snapshots/	study results, research notes, pictures
specs/, briefs/	design specs and build notes


License

MIT, see LICENSE. Copyright (c) 2026 Jay the Eternal.
