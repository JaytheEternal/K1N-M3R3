import os, sys, wgpu

code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "particles.wgsl")).read()

adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
print("device:", adapter.info["device"])
device = adapter.request_device_sync(required_features=["shader-int64", "shader-int64-atomic-all-ops"])

try:
    module = device.create_shader_module(code=code)

    entries = []
    for b in range(9):
        t = wgpu.BufferBindingType.uniform if b < 2 else wgpu.BufferBindingType.storage
        entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE, "buffer": {"type": t}})
    bgl = device.create_bind_group_layout(entries=entries)
    pl = device.create_pipeline_layout(bind_group_layouts=[bgl])

    for name in ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death", "s_local", "s_blocks", "s_scatter",
                 "s_birth", "sum_parts", "sum_field", "math_check"]:
        device.create_compute_pipeline(layout=pl, compute={"module": module, "entry_point": name})
        print("pipeline", name, "OK")

    print("COMPILE OK")
except Exception as e:
    print("COMPILE FAILED:", e)
    sys.exit(1)
