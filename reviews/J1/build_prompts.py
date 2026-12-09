# build_prompts.py -- builds the J1 review prompts (DeadLeagueBot method: header + ONE question + code).
# Claude-written builder (token rule). Output: prompt-Q1..Q4.txt (Qwen4, one question each) + prompt.txt (all).
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GPU = os.path.normpath(os.path.join(HERE, "..", "..", "gpu"))


def numbered(path, a=1, b=None):
    lines = open(path, encoding="utf-8").read().splitlines()
    b = b or len(lines)
    return "\n".join(f"{i:4d}  {lines[i - 1]}" for i in range(a, b + 1))


HEADER = """You are a code REVIEWER. Below is a NEW WGSL compute shader, field_globe.wgsl (wgpu on Vulkan, AMD GPU,
extensions shader-int64 + shader-int64-atomic-all-ops). It is the GPU twin of a numpy answer key (globe_cpu.py,
also below) and must produce the SAME integers, bit for bit.
What it does: the world is a cube-sphere of S = 6*N*N squares and F food channels; field index i = c*S + sq.
Each step: (1) sun_planet adds sunlight to channel 0 of every square (fixed point: light = (K * cos^beam * area)
>> 27); (2) diffuse_decay_globe: every value sends floor(f * wself[sq*4+d] >> 16) toward each of its 4 neighbours
(each direction floored separately) and receives floor(f_neighbour * win[sq*4+d] >> 16); then decay removes
(nf * dk + random) >> 32 (stochastic rounding); (3) hash_check is a test helper.
BY DESIGN (not bugs): integers only, no floats, so the result never depends on thread order; win[sq,d] is a
precomputed copy of the neighbour's own wself for the direction pointing back, so sent == received exactly;
sun_planet updates src IN PLACE with one thread per square and no other thread touches that square in that
dispatch; src/dst ping-pong between steps; the driver clears Totals before each step, then runs sun_planet and
diffuse_decay_globe as two dispatches in ONE compute pass; pipelines use layout "auto"; the workgroup totals are
tree sums followed by ONE 64-bit atomicAdd per workgroup; the 2-D dispatch index is gid.y*(groups_x*256)+gid.x.
Allowed ranges: N 2..2048, F 2..64, beam 1..256, field values 0..2^32-1, wself/win entries 0..65536 (each row
sums to <= 65536), dk < 2^31, K up to 2^40, nq = unit normal * 32768 (int32), aq about 3000..5000.
Answer EACH question separately. For each: say YES or NO, quote the exact shader line(s) with their numbers, and
give a concrete input that shows the problem. If you find no problem, say NO and stop for that question.
Do not suggest style changes.
"""

QUESTIONS = [
    "Q1. Can any value in the allowed ranges make an integer operation in the shader (casts between i32/u32/i64/"
    "u64, signed vs unsigned shifts, 32-bit vs 64-bit multiplication, masking) give a different number than the "
    "numpy code below?",
    "Q2. Can any thread read or write outside an array, or use a wrong index (c, sq, d, base, the nbr lookup, nq "
    "or aq), including the last partly filled workgroup, sizes where F*S is not a multiple of 256, and large sizes "
    "where the 2-D dispatch is used (gid.y > 0)?",
    "Q3. Can two threads race (one writes what another reads in the same dispatch), can a workgroupBarrier be "
    "skipped or reached by only some threads, or can a workgroup sum include a value it should not?",
    "Q4. The fixed tests cover: hash at 3 keys; N=16 F=4 beam 1 and beam 8 for 100 steps; N=7 F=3 beam 2 for 30 "
    "steps; one step that overflows a square; 50 diffusion-only steps (no sun, no decay). All sizes there use one "
    "dispatch row (gid.y = 0) and K < 2^32. Which input OUTSIDE these tests would make the shader differ from "
    "numpy?",
]


def body():
    return ("\nSHADER field_globe.wgsl (line numbers on the left):\n" + numbered(os.path.join(GPU, "field_globe.wgsl"))
            + "\n\nANSWER KEY globe_cpu.py (sun helpers):\n" + numbered(os.path.join(GPU, "globe_cpu.py"), 107, 147)
            + "\n\nANSWER KEY globe_cpu.py (CpuGlobe.step steps 1-3):\n"
            + numbered(os.path.join(GPU, "globe_cpu.py"), 246, 278) + "\n")


def main():
    b = body()
    for k, q in enumerate(QUESTIONS, 1):
        with open(os.path.join(HERE, f"prompt-Q{k}.txt"), "w", encoding="utf-8") as f:
            f.write(HEADER + "\n" + q + "\n" + b)
    with open(os.path.join(HERE, "prompt.txt"), "w", encoding="utf-8") as f:
        f.write(HEADER + "\n" + "\n\n".join(QUESTIONS) + "\n" + b)
    print("built", len(QUESTIONS) + 1, "prompts")


if __name__ == "__main__":
    main()
