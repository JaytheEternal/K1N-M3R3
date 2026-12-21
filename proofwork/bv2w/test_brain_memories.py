import sys

import numpy as np

from brain import CpuBrains, GpuBrains

H = 16
CAP = 600
PER = 250
SEED = 11


def ok(check, name):
    print("OK: check" + str(check) + " " + name)


def fail(check, reason):
    print("FAIL: check" + str(check) + " " + reason)
    sys.exit(1)


def expect_value_error(check, what, fn):
    try:
        fn()
    except ValueError:
        return
    except Exception:
        fail(check, what + " raised something other than ValueError")
    fail(check, what + " did not raise ValueError")


def main():
    rng = np.random.default_rng(1234)
    cpu = CpuBrains(H, CAP, seed=SEED)
    gpu = GpuBrains(H, CAP, seed=SEED, per=PER)

    cpu.randomize(np.arange(CAP), 0)
    gpu.randomize(np.arange(CAP), 0)
    W_cpu, _ = cpu.get_state()
    W_gpu, _ = gpu.get_state()

    # check 1: read
    HS = rng.integers(-127, 128, size=(CAP, H), dtype=np.int32)
    cpu.set_state(W_cpu, HS)
    gpu.set_state(W_gpu, HS.copy())
    M_cpu = cpu.get_memories()
    M_gpu = gpu.get_memories()
    if M_cpu.dtype != np.dtype(np.int8):
        fail(1, "CPU get_memories dtype " + str(M_cpu.dtype) + " is not int8")
    if M_gpu.dtype != np.dtype(np.int8):
        fail(1, "GPU get_memories dtype " + str(M_gpu.dtype) + " is not int8")
    if M_cpu.shape != (CAP, H):
        fail(1, "CPU get_memories shape " + str(M_cpu.shape) + " is not (600, 16)")
    if M_gpu.shape != (CAP, H):
        fail(1, "GPU get_memories shape " + str(M_gpu.shape) + " is not (600, 16)")
    if not np.array_equal(M_cpu, cpu.get_state()[1]):
        fail(1, "CPU get_memories does not equal get_state()[1]")
    if not np.array_equal(M_gpu, gpu.get_state()[1]):
        fail(1, "GPU get_memories does not equal get_state()[1]")
    if not np.array_equal(M_cpu, HS):
        fail(1, "CPU get_memories does not equal the memories set by set_state")
    if not np.array_equal(M_gpu, HS):
        fail(1, "GPU get_memories does not equal the memories set by set_state")
    if not np.array_equal(M_gpu, M_cpu):
        fail(1, "GPU and CPU memories differ")
    ok(1, "read")

    # check 2: write
    M32 = rng.integers(-127, 128, size=(CAP, H), dtype=np.int32)
    M8 = M32.astype(np.int8)
    for dev, name in ((cpu, "CPU"), (gpu, "GPU")):
        W_before, _ = dev.get_state()
        dev.set_memories(M32)
        W_after, HS_after = dev.get_state()
        if not np.array_equal(HS_after, M32):
            fail(2, name + " set_memories with int32 did not store the memories exactly")
        if not np.array_equal(W_before, W_after):
            fail(2, name + " set_memories with int32 touched the weights")
        dev.set_memories(M8)
        W_after2, HS_after2 = dev.get_state()
        if not np.array_equal(HS_after2, M8):
            fail(2, name + " set_memories with int8 did not store the memories exactly")
        if not np.array_equal(W_before, W_after2):
            fail(2, name + " set_memories with int8 touched the weights")
    ok(2, "write")

    # check 3: copy
    cpu.set_state(W_cpu, HS.copy())
    HS_ref = cpu.get_state()[1]
    M_copy = cpu.get_memories()
    try:
        M_copy[:] = 0
        M_copy[0, 0] = 5
    except Exception:
        fail(3, "array returned by get_memories is not writable, copy cannot be verified")
    if not np.array_equal(cpu.get_state()[1], HS_ref):
        fail(3, "changing the array from get_memories changed the CPU state")
    ok(3, "copy")

    # check 4: range
    HS_bad = HS.copy()
    HS_bad[0, 0] = 200
    try:
        cpu.set_state(W_cpu, HS_bad)
    except Exception:
        fail(4, "CPU set_state rejected an int32 value that only get_memories must reject")
    try:
        gpu.set_state(W_gpu, HS_bad.copy())
    except Exception:
        fail(4, "GPU set_state rejected an int32 value that only get_memories must reject")
    expect_value_error(4, "CPU get_memories with a memory of 200", cpu.get_memories)
    expect_value_error(4, "GPU get_memories with a memory of 200", gpu.get_memories)
    for edge in (128, -128):
        HS_edge = HS.copy()
        HS_edge[1, 2] = edge
        cpu.set_state(W_cpu, HS_edge)
        gpu.set_state(W_gpu, HS_edge.copy())
        expect_value_error(4, "CPU get_memories with a memory of %d" % edge, cpu.get_memories)
        expect_value_error(4, "GPU get_memories with a memory of %d" % edge, gpu.get_memories)
    ok(4, "range")

    # check 5: shape
    cpu.set_state(W_cpu, HS.copy())
    gpu.set_state(W_gpu, HS.copy())
    Mbad = np.zeros((CAP - 1, H), dtype=np.int8)
    for dev, name in ((cpu, "CPU"), (gpu, "GPU")):
        W_before, HS_before = dev.get_state()
        expect_value_error(5, name + " set_memories with shape (599, 16)",
                           lambda dev=dev: dev.set_memories(Mbad))
        W_after, HS_after = dev.get_state()
        if not np.array_equal(W_before, W_after):
            fail(5, name + " set_memories with a bad shape changed the weights")
        if not np.array_equal(HS_before, HS_after):
            fail(5, name + " set_memories with a bad shape changed the memories")
    ok(5, "shape")

    # check 6: round trip at the extremes
    M_ext = rng.integers(-127, 128, size=(CAP, H), dtype=np.int8)
    M_ext[0, :] = -127
    M_ext[1, :] = 127
    M_ext[2, :] = 127
    M_ext[3, :] = -127
    for dev, name in ((cpu, "CPU"), (gpu, "GPU")):
        dev.set_memories(M_ext)
        back = dev.get_memories()
        if not np.array_equal(back, M_ext):
            fail(6, name + " did not round trip extreme memories through set_memories")
        dev.set_state(dev.get_state()[0], M_ext.astype(np.int32))
        back2 = dev.get_memories()
        if not np.array_equal(back2, M_ext):
            fail(6, name + " did not round trip extreme memories through set_state")
    ok(6, "round trip at the extremes")

    print("BRAIN MEMORIES OK")


if __name__ == "__main__":
    main()
