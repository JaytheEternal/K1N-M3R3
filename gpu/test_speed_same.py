# test_speed_same.py -- the speed work of January 2027 changed no world: each one is, byte for byte, the world of before it.
#   python -B test_speed_same.py [world ...]       compares with test_speed_same.json; prints SPEED SAME OK
#   python -B test_speed_same.py --store F [world ...]   writes the fingerprints of the code as it is now into F (done once, from unchanged main)
#   python -B test_speed_same.py --catch           changes one number by 1 in a running world: the comparison has to see it
#   python -B test_speed_same.py --sums            the quicker divisions and roots of spacing.wgsl against plain whole numbers, 4 million cases
# A fingerprint covers every table of the world, dead places too, at four steps, and every number of every step's report.
# All of it is whole numbers, so it holds on every card.
import hashlib
import json
import os
import sys

import kin_tmp; kin_tmp.use()
import numpy as np
import full_world as fw
import globe_cpu as gc
import globe_gpu
import recipe
import tree_start
import tree_world

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "test_speed_same.json")
SKY = dict(clouds=1, cloud_seed=9, cloud_strength16=65536)
NEW = dict(tree_rules=1, forest_spinup=30.0, tree_settle=3.0, capacity=20000)
HARD = dict(tree_living=0.9, tree_k=0.5)                      # trees that can't pay: they die of debt
SEEN = {}                                                      # what happened in these worlds, added up


def full(steps=260, spacing=0, touch=1, compass=0, bonds=True, scramble=0, **kw):
    w = fw.world(bonds=bonds, **dict(kw, **(dict(brain_scramble=1) if scramble else {})))
    return dress(w, spacing, touch, compass), steps


def dress(w, spacing=0, touch=1, compass=0):
    if w.p.tree_rules:
        tree_start.settle(w, folder="")                        # grown here, never a stored copy
    if spacing:
        w.set_spacing(spacing, touch_mode=touch)
    if compass:
        w.set_compass(True)
    return w


def small(steps=260, **kw):
    p = dict(dict(N=16, F=4, n0=200, capacity=800, seed=3, forests=1, forest_share=0.5, forest_spinup=20.0), **kw)
    return dress(globe_gpu.GpuGlobe(gc.GlobeParams(**p))), steps


WORLDS = dict(
    # the new trees
    new_all=lambda: full(spacing=4, compass=1, **NEW, **SKY),
    new_all_seed7=lambda: full(spacing=3, compass=1, seed=7, **dict(NEW, N=48, sun_total=700.0), **SKY),
    new_no_map=lambda: full(land=False, **NEW),
    new_plain=lambda: full(land=False, genes=False, bonds=False, **NEW),
    new_bare_ground_light=lambda: full(tree_ground_shade=0, **NEW),
    new_often=lambda: full(tree_every=2, **NEW),
    new_poor=lambda: full(steps=430, **dict(NEW, **HARD)),
    new_borrowed_touch=lambda: full(spacing=2, touch=2, **NEW),
    new_scrambled=lambda: full(scramble=1, spacing=2, compass=1, **NEW),
    new_a_day=lambda: small(steps=4400, tree_rules=1, tree_settle=5.0, sun_total=80.0),
    new_two_foods=lambda: small(steps=700, tree_rules=1, tree_settle=5.0, sun_total=80.0, sun_split16=32768, bp_on=1),
    new_tox=lambda: small(steps=700, tree_rules=1, tree_settle=5.0, sun_total=80.0, tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384),
    new_settle=lambda: full(steps=1, **dict(NEW, tree_settle=40.0)),
    # today's trees
    old_all=lambda: full(spacing=4, compass=1, **SKY),
    old_all_seed7=lambda: full(spacing=3, compass=1, seed=7, N=48, sun_total=700.0, **SKY),
    old_ties=lambda: full(),
    old_no_ties=lambda: full(bonds=False, compass=1),
    old_borrowed_touch=lambda: full(spacing=16, touch=2, steps=100),
    old_scrambled=lambda: full(scramble=1, spacing=2, compass=1),
    old_two_foods=lambda: small(sun_split16=32768, bp_on=1, steps=400),
    old_tox=lambda: small(tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384, steps=700),
    old_bacteria_brains=lambda: small(sun_split16=32768, bp_on=1, brains=1, brain_v2=1, steps=300),
    no_trees=lambda: small(forests=0, steps=400),
    lowlands=lambda: (recipe.new("lowlands", recipe.lowlands_params(N=32, seed=4)), 260),
)


def md5(a):
    return hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()


def tables(w):
    """every table of the world: full_world.state and what it leaves out"""
    d = fw.state(w)
    d = {k: v if isinstance(v, str) else repr(v) for k, v in d.items()}
    settings = sorted((k, d.pop(k)) for k in list(d) if k.startswith("p_"))
    d["settings"] = hashlib.md5(repr(settings).encode()).hexdigest()
    d["light"] = md5(w.light())
    if getattr(w, "spacing", 0):
        d["touch"] = md5(w.touch())
    if w.chem_on:
        d["genome"] = md5(w.genome())
    return d


def report(r):
    d = {k: int(v) for k, v in r.items() if k != "forest"}
    d.update(("forest_" + k, int(v)) for k, v in (r.get("forest") or {}).items())
    return d


def one(name, spoil=0):
    w, steps = WORLDS[name]()
    looks = sorted({1, 44, steps // 2, steps} - set(range(steps + 1, 50)))
    out, sums = dict(start=tables(w), looks={}), hashlib.md5()
    seen = SEEN.setdefault(name, {})
    for t in range(1, steps + 1):
        if t == spoil:
            lm = w.light_mult()
            lm[int(np.argmax(w.light()))] -= 1                 # one square gets 1/65536 less light from now on
            w.set_light_mult(lm)
        r = report(w.step())
        assert r["error"] == 0 and not r["overflow"], "%s step %d: books off" % (name, t)
        sums.update(json.dumps(r, sort_keys=True).encode())
        for k in ("births", "deaths", "bonds_made", "bonds_died", "bonds_snapped", "forest_births", "forest_sprouts", "forest_deaths_soil",
                  "forest_deaths_debt", "forest_fruit"):
            seen[k] = seen.get(k, 0) + r.get(k, 0)
        seen["n_alive"] = r["n_alive"]
        if t in looks:
            out["looks"][str(t)] = dict(tables(w), reports=sums.hexdigest())
    return out


def differ(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted(set(a) | set(b)) for x in differ(a.get(k), b.get(k), path + "/" + k)]
    return [] if a == b else [path]


def sums():
    """The quick divisions and roots of spacing.wgsl, taken from the file itself, on the card; numpy works the same out the long way."""
    import wgpu
    with open(os.path.join(HERE, "spacing.wgsl"), encoding="utf-8") as f:
        text = f.read()

    def function(name):
        at = text.index("\nfn %s(" % name) + 1
        return text[at:text.index("\n}\n", at) + 3]
    code = "".join(function(name) for name in ("u2i", "iabs", "isqrt64", "isqrt_near", "share16", "toward")) + """
@group(0) @binding(0) var<storage, read> A: array<vec4<u32>>;
@group(0) @binding(1) var<storage, read_write> B: array<vec4<u32>>;
@compute @workgroup_size(64) fn try_out(@builtin(global_invocation_id) g: vec3<u32>) {
    let a = A[g.x];                                   // energy of the other, own energy, gap, then distance (top 16 bits) and dx
    let give = u64(a.z) * u64(share16(u64(a.x), u64(a.x) + u64(a.y)));
    let d = a.w >> 16u;
    let dx = i64(a.w & 65535u) - 32768li;
    let sq = (u64(a.x) * u64(a.y)) >> 20u;
    B[g.x] = vec4<u32>(share16(u64(a.x), u64(a.x) + u64(a.y)), bitcast<u32>(i32(toward(dx, u32((u64(iabs(dx)) * give) >> 17u) / d))),
                       isqrt_near(sq), u32(isqrt64(sq)));
}"""
    dev, U = globe_gpu.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=4, capacity=8, seed=1)).device, wgpu.BufferUsage
    pipe = dev.create_compute_pipeline(layout="auto", compute=dict(module=dev.create_shader_module(code=code), entry_point="try_out"))
    rng, n, bad = np.random.default_rng(1), 1 << 20, 0
    for kind in range(4):
        a = rng.integers(0, 1 << 32, (n, 4), np.uint64) >> (rng.integers(0, 32, (n, 4), np.uint64) if kind else np.uint64(0))
        near = a[:, 0].astype(np.int64)
        if kind == 2:                                          # energies close together, or both near the top
            a[:, 1] = np.clip(near + rng.integers(-3, 4, n), 0, (1 << 32) - 1)
        if kind == 3:                                          # shares that come out even, and one beside that
            a[:, 1] = np.clip(near * rng.integers(0, 70000, n) + rng.integers(-1, 2, n), 0, (1 << 32) - 1)
        a[:, 1] += a[:, 0] + a[:, 1] == 0
        a[:, 2] %= np.uint64(65535)
        d, dx = rng.integers(1, 65536, n, np.uint64), rng.integers(-32768, 32768, n)
        a[:, 3] = (d << np.uint64(16)) | (dx + 32768).astype(np.uint64)
        src = dev.create_buffer_with_data(data=a.astype(np.uint32).tobytes(), usage=U.STORAGE)
        dst = dev.create_buffer(size=16 * n, usage=U.STORAGE | U.COPY_SRC)
        group = dev.create_bind_group(layout=pipe.get_bind_group_layout(0), entries=[
            dict(binding=i, resource=dict(buffer=b, offset=0, size=16 * n)) for i, b in enumerate((src, dst))])
        enc = dev.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(pipe)
        cp.set_bind_group(0, group)
        cp.dispatch_workgroups(n // 64)
        cp.end()
        dev.queue.submit([enc.finish()])
        got = np.frombuffer(dev.queue.read_buffer(dst), np.uint32).reshape(n, 4)
        share = (a[:, 0] << np.uint64(16)) // (a[:, 0] + a[:, 1])
        long = np.abs(dx) * (a[:, 2] * share).astype(np.int64) // (131072 * d.astype(np.int64))     # one cut toward zero, as before
        sq = (a[:, 0] * a[:, 1]) >> np.uint64(20)
        root, one_more = got[:, 2].astype(np.uint64), got[:, 2].astype(np.uint64) + np.uint64(1)
        for wrong in (got[:, 0] != share, got[:, 1].view(np.int32) != np.where(dx > 0, -long, long), got[:, 2] != got[:, 3],
                      (root * root > sq) | (one_more * one_more <= sq)):
            bad += int(np.count_nonzero(wrong))
    print("sums that came out differently:", bad)
    print("BAD" if bad else "SPEED SUMS OK")
    return 1 if bad else 0


def main():
    args = sys.argv[1:]
    if "--sums" in args:
        return sums()
    only = [a for a in args if a in WORLDS] or list(WORLDS)
    if "--catch" in args:
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
        bad = differ({"new_all": old["new_all"]}, {"new_all": one("new_all", spoil=100)})
        early = [x for x in bad if "/start" in x or "/looks/1/" in x or "/looks/44/" in x]
        print("1/65536 less light on one square from step 100 on:", len(bad), "parts differ, before step 100:", len(early))
        ok = bad and not early
        print("SPEED CATCH OK" if ok else "BAD")
        return 0 if ok else 1
    now = {}
    for name in only:
        now[name] = one(name)
        print("ran ", name, SEEN[name] if "--store" in args or "-v" in args else "", flush=True)
    if "--store" in args:
        with open(args[args.index("--store") + 1], "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(now, indent=1, sort_keys=True) + "\n")
        print("stored", len(now), "worlds")
        return 0
    with open(FILE, encoding="utf-8") as f:
        old = json.load(f)
    bad = [x for n in only for x in differ(old.get(n), now[n], "/" + n)]
    if bad:
        print("DIFFERENT:", *bad[:60], sep="\n  ")
        return 1
    print("SPEED SAME OK (%d worlds)" % len(only))
    return 0


if __name__ == "__main__":
    sys.exit(main())
