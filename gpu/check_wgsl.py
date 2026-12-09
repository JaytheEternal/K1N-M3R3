import os
import sys

import wgpu

code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "field.wgsl")).read()

adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
print("device:", adapter.info["device"])

device = adapter.request_device_sync(required_features=["shader-int64", "shader-int64-atomic-all-ops"])

try:
    module = device.create_shader_module(code=code)
    for name in ["sun_add", "diffuse_decay", "hash_check"]:
        device.create_compute_pipeline(layout="auto", compute={"module": module, "entry_point": name})
        print("pipeline", name, "OK")
except Exception as e:
    print("COMPILE FAILED:", e)
    sys.exit(1)

print("COMPILE OK")
