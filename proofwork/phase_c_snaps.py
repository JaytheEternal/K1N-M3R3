"""Phase C snapshots (Claude, 12/12): pictures drawn from the runs' own saves with snap_globe.render, NO GPU and no
world rebuilt (a stand-in object reads parts + field from the .kin file), so it never disturbs a running batch.
Usage (repo root): python -B proofwork/phase_c_snaps.py OUT_DIR [seed]
Writes <arm>_s<seed>_day<d>_map.png for every save, year-end spheres, and compare_year_end_s<seed>.png (3 arms side
by side with captions)."""
import glob
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'gpu'))
import numpy as np                      # noqa: E402
from PIL import Image, ImageDraw        # noqa: E402
import globe_cpu as gc                  # noqa: E402
import globe_geom as gg                 # noqa: E402
import snap_globe as sg                 # noqa: E402

ARMS = (('S1-H64', 'c_s1_h64'), ('S1-H96', 'c_s1_h96'), ('S0-H64', 'c_s0_h64'))
_GEOM = {}


class SavedWorld:
    """Just enough of a world for snap_globe.render: p, t, geom, get_parts(), get_field()."""

    def __init__(self, path):
        with np.load(path, allow_pickle=False) as z:
            self.p = gc.GlobeParams(**json.loads(str(z['settings'])))
            self.t = int(z['t'])
            self._parts = z['parts'].astype(np.uint32)
            self._field = z['field'].astype(np.uint32)
        key = (self.p.N, self.p.d16, self.p.field_init)
        if key not in _GEOM:
            _GEOM[key] = gg.build_geom(self.p.N, d16=self.p.d16, init_amount=self.p.field_init * self.p.Q)
        self.geom = _GEOM[key]

    def get_parts(self):
        return self._parts

    def get_field(self):
        return self._field


def caption(img, text):
    out = Image.new('RGB', (img.width, img.height + 22), 'black')
    ImageDraw.Draw(out).text((4, 4), text, fill='white')
    out.paste(img.convert('RGB'), (0, 22))
    return out


def main():
    out = sys.argv[1]
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    os.makedirs(out, exist_ok=True)
    ends = []
    for label, pre in ARMS:
        saves = sorted(glob.glob(os.path.join(ROOT, 'saves', f'{pre}_s{seed}', 'baseline_step*.kin')))
        for path in saves:
            w = SavedWorld(path)
            day = w.t // w.p.day_steps
            alive = int((w.get_parts()[gc.ROW_ALIVE] == 1).sum())
            text = f'{label} seed {seed}  after {day} days ({gc.sim_clock(w.t, w.p)})  alive {alive:,}'
            img = caption(sg.render(w, 'map', 99.9, 2), text)
            img.save(os.path.join(out, f'{label}_s{seed}_day{day:02d}_map.png'))
            print('wrote', label, day, flush=True)
            if path == saves[-1]:
                ends.append(img)
                caption(sg.render(w, 'sphere', 99.9, 2), text).save(
                    os.path.join(out, f'{label}_s{seed}_day{day:02d}_sphere.png'))
    if ends:
        W = sum(i.width for i in ends) + 8 * (len(ends) - 1)
        comp = Image.new('RGB', (W, max(i.height for i in ends)), (40, 40, 40))
        x = 0
        for i in ends:
            comp.paste(i, (x, 0))
            x += i.width + 8
        comp.save(os.path.join(out, f'compare_year_end_s{seed}.png'))
        print('wrote compare', flush=True)


if __name__ == '__main__':
    main()
