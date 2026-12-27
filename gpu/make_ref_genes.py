# make_ref_genes.py -- ref_genes.json: 120 steps of the small world on the natural map by the code BEFORE the genes (run once, 12/26).
import json

import globe_gpu
import terrain
import tr1_world


def world():
    """The small TR1 world with the natural map switched on, as bp_terrain.run does it for the arm nat."""
    w = globe_gpu.GpuGlobe(tr1_world.params())
    w.set_terrain(terrain.build(w.p, w.geom, w.K, regions=True, sham=False, natural=True), 32768)
    return w


def drive(w, n=120):
    """n steps -> (the reports, the digest of everything that must match)."""
    steps = [tr1_world.report(w.step()) for _ in range(n)]
    return steps, tr1_world.digest(tr1_world.snapshot(w))


if __name__ == "__main__":
    ref_steps, dig = drive(world())
    assert all(s["error"] == 0 and s["overflow"] == 0 for s in ref_steps)
    with open("ref_genes.json", "w") as fh:
        json.dump(dict(steps=ref_steps, digest=dig), fh)
    print("REF OK alive", ref_steps[-1]["n_alive"], "births", sum(s["births"] for s in ref_steps),
          "deaths", sum(s["deaths"] for s in ref_steps))
