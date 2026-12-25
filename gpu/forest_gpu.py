import os
import sys
import numpy as np
import wgpu
import forest_ref as fr


def make_device():
    adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    return adapter.request_device_sync(
        required_features=["shader-int64", "shader-int64-atomic-all-ops"])


class ForestRig:
    def __init__(self, device, nbr, light16):
        self.device = device
        self.queue = device.queue
        nbr = np.asarray(nbr)
        S = nbr.shape[0]
        light16 = np.asarray(light16)
        if nbr.shape != (S, 4):
            raise ValueError("nbr must have shape (S, 4)")
        if light16.shape != (S,):
            raise ValueError("light16 must have shape (S,)")
        if int(nbr.min()) < 0 or int(nbr.max()) >= S:
            raise ValueError("nbr values out of range")
        params = device.create_buffer(
            size=16, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.params = params
        self.cover = []
        self.soil = []
        for c in range(2):
            cb = device.create_buffer(
                size=4 * S,
                usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                | wgpu.BufferUsage.COPY_DST)
            sb = device.create_buffer(
                size=4 * S,
                usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                | wgpu.BufferUsage.COPY_DST)
            self.cover.append(cb)
            self.soil.append(sb)
        kq = device.create_buffer(
            size=4 * S, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
        light = device.create_buffer(
            size=4 * S, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
            | wgpu.BufferUsage.COPY_DST)
        nbrb = device.create_buffer(
            size=16 * S, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
        self.kq = kq
        self.light = light
        self.nbrb = nbrb
        self.queue.write_buffer(light, 0, np.asarray(light16, dtype=np.uint32))
        self.queue.write_buffer(nbrb, 0, nbr.reshape(-1).astype(np.uint32))
        code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "forest.wgsl")).read()
        module = device.create_shader_module(code=code)
        self.pipe = device.create_compute_pipeline(
            layout="auto", compute=dict(module=module, entry_point="forest_tick"))
        size = 4 * S

        def e(b, buf, sz):
            return dict(binding=b, resource=dict(buffer=buf, offset=0, size=sz))

        self.bg = []
        for c in range(2):
            self.bg.append(device.create_bind_group(
                layout=self.pipe.get_bind_group_layout(0),
                entries=[e(0, params, 16), e(1, self.cover[c], size), e(2, self.soil[c], size),
                         e(3, kq, size), e(4, light, size), e(5, nbrb, 16 * S),
                         e(6, self.cover[1 - c], size), e(7, self.soil[1 - c], size)]))
        self.S = S
        self.cur = 0

    def set_light(self, light16):
        """spec TR1 dark hook: rewrite the trees' own sunlight (uint32 (S,))."""
        a = np.asarray(light16)
        if a.shape != (self.S,):
            raise ValueError("light16 must have shape (S,)")
        self.queue.write_buffer(self.light, 0, a.astype(np.uint32))

    def upload(self, cover, soil, kq32):
        cover = np.asarray(cover)
        soil = np.asarray(soil)
        kq32 = np.asarray(kq32)
        for x in (cover, soil, kq32):
            if x.shape != (self.S,):
                raise ValueError("input must have shape (S,)")
        if not np.all((cover == 0) | (cover == 255)):
            raise ValueError("cover values must be 0 or 255")
        if int(cover.max()) not in (0, 255):
            raise ValueError("cover values must be 0 or 255")
        if int(soil.max()) > 65536:
            raise ValueError("soil values must be <= 65536")
        if int(kq32.max()) >= 2 ** 32:
            raise ValueError("kq32 values must be < 2**32")
        c = self.cur
        self.queue.write_buffer(self.cover[c], 0, cover.astype(np.uint32))
        self.queue.write_buffer(self.soil[c], 0, soil.astype(np.uint32))
        self.queue.write_buffer(self.kq, 0, kq32.astype(np.uint32))

    def tick(self, seed, t):
        self.queue.write_buffer(
            self.params, 0,
            np.array([self.S, int(fr.tick_key(seed, t)), 0, 0], dtype=np.uint32))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe)
        cp.set_bind_group(0, self.bg[self.cur])
        cp.dispatch_workgroups((self.S + 63) // 64, 1, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])
        self.cur = 1 - self.cur

    def run(self, seed, t0, n_ticks):
        for t in range(t0, t0 + n_ticks):
            self.tick(seed, t)

    def read(self):
        cover = np.frombuffer(
            self.device.queue.read_buffer(self.cover[self.cur]),
            dtype=np.uint32).copy()
        soil = np.frombuffer(
            self.device.queue.read_buffer(self.soil[self.cur]),
            dtype=np.uint32).copy()
        return cover, soil


if __name__ == "__main__" and "--selftest" in sys.argv:
    import globe_geom as gg
    geom = gg.build_geom(32)
    S = geom["S"]
    nbr = geom["nbr"].astype(np.int64).reshape(S, 4)
    light = fr.light16(geom["centre"])
    cover, soil, kq = fr.init_state(1, S)
    rig = ForestRig(make_device(), nbr, light)
    rig.upload(cover, soil, kq)
    for t in range(300):
        rig.tick(1, t)
        cover, soil = fr.tick(cover, soil, light, kq, nbr, 1, t)
        if t % 50 == 49:
            gc_, gs_ = rig.read()
            if not (np.array_equal(gc_, cover) and np.array_equal(gs_, soil)):
                nd = int(np.count_nonzero((gc_ != cover) | (gs_ != soil)))
                print("FAIL tick", t, "diff squares", nd)
                sys.exit(1)
    print("cover share", float((cover == 255).mean()))
    print("FB SELFTEST OK")
