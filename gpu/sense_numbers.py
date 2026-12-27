# sense_numbers.py -- the measured sizes the brain senses are scaled by (spec BV2 v2: calib), in a small text file that
# is part of the repo, so a fresh download can make study worlds and run every test. The numbers came from
# runs/bv2-v2/<name>/calib.npz (made by bv2_sense.py), which is too bulky a folder to publish.
import json
import os

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sense_numbers.json")


def load(name):
    """dict number name -> int of one calibration: "sense-v9" (before brains) or "sense-brain" (study worlds)."""
    with open(FILE, "r") as fh:
        return json.load(fh)[name]
