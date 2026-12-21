# Builds proofwork/review-s1-prompt.txt = spec-S1 (code-job part) + the current code it touches. Run from the repo root.
spec = open('proofwork/spec-S1.txt', encoding='utf-8').read()
body = 'WHY\n' + spec.split('WHY\n', 1)[1].split('\nG. AFTER THE PROOF')[0]
def lines(path, a, b):
    return '\n'.join(open(path, encoding='utf-8').read().splitlines()[a - 1:b])
def block(path, start, end):
    t = open(path, encoding='utf-8').read()
    i = t.index(start)
    return t[i:t.index(end, i)].rstrip()
g = 'gpu/'
parts = [
    ('globe_cpu.py: GlobeParams brain fields + start of __post_init__', lines(g + 'globe_cpu.py', 48, 58)),
    ('globe_cpu.py: CpuGlobe.__init__', lines(g + 'globe_cpu.py', 215, 226)),
    ('particles_globe.wgsl: end of struct PParams', lines(g + 'particles_globe.wgsl', 30, 36)),
    ('particles_globe.wgsl: h3, u2i', block(g + 'particles_globe.wgsl', '// wc.hash3(slot, key, stream)', 'fn vget')),
    ('particles_globe.wgsl: is_alive, cell_of', block(g + 'particles_globe.wgsl', 'fn is_alive', '// Exact floor(sqrt')),
    ('particles_globe.wgsl: b_senses (whole) + start of p_move_death (the old food pull)',
     block(g + 'particles_globe.wgsl', '// spec v0.5 stage S0 senses', 'var tx = ((fxp - fxm)')
     + '\n        var tx = ((fxp - fxm) * tg) >> 21u;'),
    ('globe_gpu.py: _write_pparams', block(g + 'globe_gpu.py', '    def _write_pparams', '    def _write_pstep')),
    ('savegame.py: make', block(g + 'savegame.py', 'def make(kind, p)', 'def save(')),
    ('baseline_run.py: flags + world creation', lines(g + 'baseline_run.py', 180, 196)),
    ('viewer.py: make_world + Viewer params', lines(g + 'viewer.py', 65, 81)),
]
hdr = ("You are reviewing ONE SPEC for a change to existing, working, proven GPU code (Python + WGSL). The current code it "
       "touches is pasted below the spec. Do NOT write code. List ONLY what is impossible, contradictory, ambiguous, or would "
       "break bit-for-bit GPU == CPU equality when brain_senses = 0, or would make the proof anchors (section E) unable to "
       "pass on correct code (numbered, one line each, quote the words). AT MOST 5, most serious first. If there is nothing, "
       "reply exactly: SPEC OK\n\n")
out = hdr + 'SPEC v0.6 C1 - SENSE STAGE S1: THE FOOD SLOPE (owner-approved; D1 = YES: the CPU guard is in)\n' + body.strip() + '\n'
for name, code in parts:
    out += '\n=== CURRENT CODE: ' + name + ' ===\n' + code + '\n'
open('proofwork/review-s1-prompt.txt', 'w', encoding='utf-8', newline='\n').write(out)
print(len(out), 'chars')
