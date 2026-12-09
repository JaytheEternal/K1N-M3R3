# build_prompts.py -- builds the J2 review prompts (DeadLeagueBot method: header + ONE question + code).
# Claude-written builder (token rule). Output: prompt-Q1..Q4.txt (Qwen4, one question each) + prompt.txt (all).
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GPU = os.path.normpath(os.path.join(HERE, "..", "..", "gpu"))


def numbered(path, a=1, b=None):
    lines = open(path, encoding="utf-8").read().splitlines()
    b = b or len(lines)
    return "\n".join(f"{i:4d}  {lines[i - 1]}" for i in range(a, b + 1))


HEADER = """You are a code REVIEWER. Below are the CHANGED parts of a WGSL compute shader, particles_globe.wgsl (wgpu on
Vulkan, AMD GPU, extensions shader-int64 + shader-int64-atomic-all-ops). It moves creatures on a cube-sphere globe and
must give the SAME integers, bit for bit, as a numpy answer key (globe_geom.cross and globe_cpu.py, also below).
The globe: 6 cube faces of N x N squares, S = 6*N*N squares. A creature has a face (row ROW_FACE), a position (u, v)
on that face in [0, L), L = N*65536 (16.16 fixed point, rows ROW_PX = u, ROW_PY = v) and a velocity (ROW_VX = vu,
ROW_VY = vv). Its square is face*N*N + (u >> 16)*N + (v >> 16); the field index of channel c is c*S + square.
What changed (the rest of the file is a proven flat-world shader and is not shown): cross_side/cross move a point that
left its face onto the neighbouring face using the edge map em (6, 4, 7) = (nf, d', rev, R00, R01, R10, R11), at most
2 rounds; taxis reads channel 0 of the 4 neighbour squares through the nbr table (S, 4) = (+u, -u, +v, -v); the move,
the detritus square and the birth position go through cross(); cross_check is a test entry point.
BY DESIGN (not bugs): integers only; wrapl is no longer used; the move cost uses the ROTATED velocity (as the CPU does);
taxis uses the square BEFORE the move, detritus the square AFTER it; one thread per creature, no thread writes another
creature's rows in p_move_death; pipelines use layout "auto"; the 2-D dispatch index is gid.y*(pgx*256)+gid.x.
Allowed ranges: N 2..2048; |vu|, |vv| <= 65536 after the speed limit; birth offsets |ox|, |oy| <= 113538
(gauss is within +-227077, so16 = 32768); em entries: nf 0..5, d' 0..3, rev 0/1, R entries -1/0/1.
Answer EACH question separately. For each: say YES or NO, quote the exact shader line(s) with their numbers, and
give a concrete input that shows the problem. If you find no problem, say NO and stop for that question.
Do not suggest style changes.
"""

QUESTIONS = [
    "Q1. For an allowed input, can cross_side or cross give a different (face, a, b, vu, vv) than the numpy "
    "_cross_side / cross below (side order, the choice of d, select() argument order, i32 vs i64 compares, the "
    "2-round limit)? Give the input and both results.",
    "Q2. Can any array index go out of range or be wrong: cell_of, nbr[sq*4+d], fld[...] in taxis and detritus, "
    "em[(f*4+d)*7+k], or can u32(r.a) / u32(r.b) be negative or >= L after cross() for an allowed input?",
    "Q3. Compare p_move_death and s_birth with the CPU answer key (globe_cpu.py lines below): is there any "
    "difference in which square taxis reads, which velocity is stored and used for the cost, which square gets the "
    "detritus, or which face/position the child gets? Quote both sides.",
    "Q4. The fixed tests run cross_check on 15,000 points (N=16 and N=7, all 4 corner types of every face, offsets "
    "up to 3 squares, velocities within +-65536, a 2-D dispatch). Which CHANGED code is NOT exercised by these tests "
    "(taxis, move, detritus, birth), and give one concrete input where it could be wrong without the tests noticing.",
]


def body():
    w = os.path.join(GPU, "particles_globe.wgsl")
    return ("\nSHADER particles_globe.wgsl, changed parts (line numbers on the left):\n"
            + numbered(w, 60, 90) + "\n...\n" + numbered(w, 100, 220) + "\n...\n" + numbered(w, 427, 519)
            + "\n...\n" + numbered(w, 586, 622) + "\n...\n" + numbered(w, 674, 690)
            + "\n\nANSWER KEY globe_geom.py (crossing):\n" + numbered(os.path.join(GPU, "globe_geom.py"), 82, 122)
            + "\n\nANSWER KEY globe_cpu.py (creature step: taxis, move, cost, death, births):\n"
            + numbered(os.path.join(GPU, "globe_cpu.py"), 280, 400) + "\n")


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
