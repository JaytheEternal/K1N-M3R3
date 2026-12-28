"""model_speed.py - what each model load did, read from the server logs (spec-MODELSPEED.md). Only reads. Stdlib only."""

import sys

KEYS = ("start", "end", "file", "context", "kv", "spec", "slots", "free_mib", "gpu_mib", "host_mib", "left_mib",
        "samples", "tokens", "avg", "first", "last", "step_first_ms", "step_last_ms")


def read_loads(lines):
    raise NotImplementedError


def log_files(path):
    raise NotImplementedError


def table(rows):
    raise NotImplementedError


def main(argv):
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
