import os, sys
import numpy as np
GPU = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gpu"))
sys.path.insert(0, GPU)
import globe_cpu as gc, field_cpu as fc, test_field_globe as T
M = 0xFFFFFFFF


def expected(f0row, nq, aq, sv, K, beam):
    dot = (nq.astype(np.int64) * np.array(sv, dtype=np.int64)).sum(axis=1)
    c = np.where(dot > 0, dot >> 15, 0)
    cb = c.copy()
    for _ in range(beam - 1):
        cb = (cb * c) >> 15
    light = (np.uint64(K) * cb.astype(np.uint64) * aq.astype(np.uint64)) >> np.uint64(27)
    return (f0row.astype(np.uint64) + light) & np.uint64(M), int(light.astype(object).sum())


def run_case(tag, claim, beam, K, nq0=None, N=2):
    p = T.params(N=N, F=2, D=0.0, decay=0.0, sun_beam=beam)
    cpu = gc.CpuGlobe(p)
    geom = dict(cpu.geom)
    geom["nq"] = cpu.geom["nq"].copy()
    if nq0 is not None:
        geom["nq"][0] = nq0
    rig = T.FieldRig(p, geom)
    f0 = cpu.get_field()
    rig.set_field(f0)
    G = rig.step(0, K)
    got = rig.get_field()[0].astype(np.uint64)
    want, sun_sum = expected(f0[0], geom["nq"], geom["aq"], gc.sun_vector(p, 0), K, beam)
    same = bool(np.array_equal(got, want)) and G["sunin"] == sun_sum
    print(f"LABEL {tag} ({claim}): GPU {'==' if same else '!='} numpy -> claim {'FALSE' if same else 'TRUE'}")
    if not same:
        i = int(np.argmax(got != want))
        print(f"  i={i}, got={got[i]}, want={want[i]}, sunin={G['sunin']}, sun_sum={sun_sum}")


def l4_case():
    p = T.params()
    cpu = gc.CpuGlobe(p)
    rig = T.FieldRig(p, cpu.geom)
    ng = (rig.n_vals + 255) // 256
    rig.groups_x = 3
    rig.groups_y = (ng + 2) // 3
    sg = (p.S + 255) // 256
    rig.sgx = 2
    rig.sgy = (sg + 1) // 2
    rig.queue.write_buffer(rig.params_buf, 0, np.array([p.N, p.F, p.S, p.dk, p.sun_beam, rig.groups_x,
                                                         rig.n_vals, rig.sgx], dtype=np.uint32))
    want_h = fc.pcg(np.arange(rig.n_vals, dtype=np.uint64) ^ np.uint64(12345)).astype(np.uint32)
    same_h = bool(np.array_equal(rig.hash(12345), want_h))
    rig.set_field(cpu.get_field())
    same_s = True
    first = ""
    for t in range(20):
        L = cpu.step()
        G = rig.step(t, cpu.K)
        ok = (G["sunin"] == L["sun_in"] and G["decay"] == L["decay_out"] and G["total"] == L["total_after"]
              and G["overflow"] == L["overflow"] and np.array_equal(rig.get_field(), cpu.get_field()))
        if not ok:
            same_s = False
            first = f"first difference at step {t}"
            break
    same = same_h and same_s
    print(f"LABEL L4 (qwen4 Q4 + ministral Q2: 2-D dispatch, groups_x=3 sgx=2, rows={rig.groups_y}): "
          f"hash {'==' if same_h else '!='}, 20 steps {'==' if same_s else '!='} -> claim {'FALSE' if same else 'TRUE'} {first}")


if __name__ == "__main__":
    run_case("L1", "gemma Q4 + ministral Q4: K*cb*aq overflows u64", 1, 2**40)
    run_case("L2", "gemma Q1: cb grows past i64 at beam 256 when nq has 32769", 256, 2**40, (32769, 0, 0), N=16)
    pK = T.params(N=16, F=2, D=0.0, decay=0.0, sun_beam=256)
    run_case("L3", "gemma Q1 with a realistic K", 256, gc.CpuGlobe(pK).K, (32769, 0, 0), N=16)
    l4_case()
    print("LABELS DONE")
