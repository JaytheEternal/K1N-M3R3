import os
import sys

import wgpu

here = os.path.dirname(os.path.abspath(__file__))

adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
print("device:", adapter.info["device"])

device = adapter.request_device_sync(required_features=["shader-int64", "shader-int64-atomic-all-ops"])


def compile_module(fname, names):
    code = open(os.path.join(here, fname)).read()
    module = device.create_shader_module(code=code)
    for name in names:
        device.create_compute_pipeline(layout="auto", compute={"module": module, "entry_point": name})
        print("pipeline", name, "OK")


try:
    compile_module("field_globe.wgsl",
                   ["sun_planet", "diffuse_decay_globe", "hash_check"])
    pg_path = os.path.join(here, "particles_globe.wgsl")
    if os.path.exists(pg_path):
        compile_module("particles_globe.wgsl",
                       ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death",
                        "s_local", "s_blocks", "s_scatter", "s_birth",
                        "sum_parts", "sum_field", "math_check"])
except Exception as e:
    print("COMPILE FAILED:", e)
    sys.exit(1)

print("COMPILE OK")
