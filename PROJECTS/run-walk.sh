#!/bin/sh
# Consult 23 persistence test. Registered arms first (both seeds), then the added controls at hz 0.
cd "$(dirname "$0")/../gpu" || exit 1
one() {
  python -B bp_walk.py --branch ../runs/f5-s$1/branch.npz --out ../runs/walk-s$1 --days 4 --cells $2 \
    >> ../PROJECTS/walk-s$1-run.log 2>&1
  echo "seed $1 $2 exit $? $(date)"
}
one 1 persist_hz0,noise_hz0
one 7 persist_hz0,noise_hz0
one 1 persist_hz4,noise_hz4
one 7 persist_hz4,noise_hz4
one 1 noisec_hz0,drift_hz0
one 7 noisec_hz0,drift_hz0
