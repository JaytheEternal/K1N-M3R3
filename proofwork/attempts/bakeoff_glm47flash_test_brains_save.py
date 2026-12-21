import sys
import os
import tempfile
import numpy as np
import brain
import savegame
import globe_cpu as gc

def print_fail(msg):
    print("FAIL: " + msg, file=sys.stderr)
    sys.exit(1)

def print_ok(msg):
    print(msg)

def test_pack_unpack():
    print("Checking pack/unpack round trip...", end=" ")
    try:
        brain.ROWS_CHUNK = 1000
        H = 16
        BW = brain.layout(H)["BW"]
        seed = 42
        W = np.array([[np.uint32(i) for i in range(BW)]], dtype=np.uint32)
        order, data = brain.pack_rows(W)
        assert np.array_equal(brain.unpack_rows(data, 1, BW), W), "n=1 round trip failed"
        assert np.array_equal(np.sort(order), np.arange(1)), "order for n=1 should be [0]"
        rng = np.random.RandomState(seed)
        W = rng.randint(0, 1000, (5, BW), dtype=np.uint32)
        order, data = brain.pack_rows(W)
        assert np.array_equal(brain.unpack_rows(data, 5, BW), W[order]), "n=5 round trip failed"
        assert np.array_equal(np.sort(order), np.arange(5)), "order for n=5 should be [0,1,2,3,4]"
        W = rng.randint(0, 1000, (2500, BW), dtype=np.uint32)
        for i in range(W.shape[0]):
            mask = rng.random(BW) < 0.01
            change = rng.randint(-10, 10, BW)
            W[i, mask] = np.clip(W[i, mask] + change[mask], 0, 1000)
        order, data = brain.pack_rows(W)
        assert len(data) < 0.25 * W.nbytes, "family rows data should be < 25% of W nbytes"
        assert np.array_equal(brain.unpack_rows(data, 2500, BW), W[order]), "n=2500 round trip failed"
        assert np.array_equal(np.sort(order), np.arange(2500)), "order for n=2500 should be [0,1,..,2499]"
        print_ok("PASS")
    except Exception as e:
        print_fail("PACK_UNPACK: " + str(e))

