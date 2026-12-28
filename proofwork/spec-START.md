# Spec START: easy start (viewer step 5, Claude 12/27)

**A. The card check in words.** New file `gpu/card_words.py`, standard library only, no wgpu. One function: `problems(card) -> list of str`; an empty list means Kinmere can run.
`card` is None when Windows offers no graphics card to us, else a dict: `name` str (may be empty), `kind` str ("DiscreteGPU", "IntegratedGPU", "CPU" or anything else), `int64` bool, `atomic64` bool, `tables` int (data tables a
program may use at once), `binding` int (bytes of the largest single table), `memory` int or None (bytes of its own memory; None = not known), `need_tables` int, `need_binding` int, `need_memory` int (what the first world needs).
- **K1** None: "Kinmere found no graphics card it can use." and then the last sentence of K8, nothing else.
- **K2** The first sentence names the card: "Your graphics card is NAME." An empty name: "Your graphics card did not give its name." It is only there when at least one of K3 to K7 follows. Then every rule that applies, in this order:
- **K3** kind "CPU": "Windows offers only a stand-in that runs on the processor, not a real graphics card." and then nothing more: K4 to K7 are left out.
- **K4** int64 or atomic64 False: "It can't count with 64-bit whole numbers, and Kinmere needs that to keep its energy books exact." (once, also when both are False)
- **K5** tables < need_tables: "It allows 16 data tables at once, and Kinmere needs 28." with the real numbers.
- **K6** binding < need_binding: "Its largest single table is 0.1 GB, and the first world needs 0.3 GB." GB = 1,000,000,000 bytes, one decimal, need rounded up, have rounded down.
- **K7** memory known and < need_memory: "It has 2.0 GB of memory, and the first world needs 2.4 GB." rounded in the same way.
- **K8** After K1 or K3 to K7 one last sentence. After K1, K3, K4 or K5: "A newer driver from the maker of your card may help; otherwise this PC needs another graphics card." When only K6 or K7 applied: "Closing other programs won't
  change this; a smaller world may fit." 
Work in whole numbers. The dict is not changed.

**B. The start.** `gpu/start.py` checks the card, then opens the viewer; a problem is a window with the sentences of A, never a crash without words. The first world is a new lowlands world with bonds, planet 64, made on the spot
(no file to download: after a few seconds 75,000 creatures live on it), shown as the turning globe, running, with the readout on. Options after `start.py` go to the viewer as they are, and then nothing is chosen for them.
**C. The folder.** `Kinmere.exe` is a small starter that runs `python\pythonw.exe -E -s -B gpu\start.py` beside it and shows a small sign until the window of Kinmere is there. Beside it also: python with only the packages needed and all licence texts, gpu, README, LICENSE, CHANGELOG.
Saves and pictures go to `saves` and `snapshots` in the folder, or to `Documents\Kinmere` when the folder can't be written to.
**D. The opening window** (Jay, 12/27: like a videogame). Kinmere.exe makes its first world, runs it a little and times one picture of each look on this PC. A window names the card, its memory and the two times, and recommends the Quality
look when 30 of its pictures a second take at most 60 % of the time, else the Performance look. The recommended look is chosen beforehand; the person may choose either, and Quality against the recommendation shows a warning. "Don't ask
again" keeps the choice in `saves/start.json`; a broken note is ignored. Closing the window ends Kinmere.
