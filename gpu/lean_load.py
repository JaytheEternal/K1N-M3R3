# lean_load.py -- load a big save with about 2 GB less memory at the peak: the same bytes reach the graphics card, piece by piece.
import numpy as np


class NoCopy(np.ndarray):
    """astype to the type it already has gives the array itself, not a second 1.5 GB"""
    def astype(self, dtype, *a, **k):
        return self if self.dtype == dtype else super().astype(dtype, *a, **k)


def lean_loading():
    """The same bytes go to the card, but each piece of the brains is sent off before the next is made: otherwise all of them wait in memory at once."""
    import brain_v2
    todo = brain_v2.GpuBrainsV2._pieces
    if getattr(todo, "lean", False):
        return

    def pieces(self):
        for x in todo(self):
            yield x
            self.device.queue.submit([])
            self.device.queue.read_buffer(self.HSb, 0, 4)      # waits until the piece has arrived
    pieces.lean = True
    brain_v2.GpuBrainsV2._pieces = pieces
    box = np.lib.npyio.NpzFile
    take = box.__getitem__
    box.__getitem__ = lambda self, key: take(self, key).view(NoCopy) if key == "bw2" else take(self, key)
