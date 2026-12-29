# sun_time.py -- how long creatures stay in the light: the bookkeeping, one array per count (spec-SUNTIME.md). numpy only.
import math

import numpy as np

COLS = ("way", "born", "dead", "looks", "lit", "shade", "home", "best", "streak", "line")


class SunTime:
    def __init__(self, cap):
        raise NotImplementedError

    def births(self, pairs):
        raise NotImplementedError

    def look(self, alive, way, light, shade, home):
        raise NotImplementedError

    def finish(self):
        raise NotImplementedError


def top(values, share):
    raise NotImplementedError
