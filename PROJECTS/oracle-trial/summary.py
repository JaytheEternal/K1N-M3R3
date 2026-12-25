"""Table of the Oracle trial: python summary.py OUTPUT_FOLDER"""
import csv, sys
from collections import defaultdict
from pathlib import Path
rows = list(csv.DictReader(open(Path(sys.argv[1]) / "results.csv", encoding="utf-8")))
print("books:", {r["first_line"] for r in rows}, "runs:", len(rows))
by = defaultdict(list)
for r in rows: by[r["arm"], int(r["steps"])].append(r)
print("arm | steps | seeds run | all creatures | g1 (min-max) | g3 (min-max) | waste eaters % (min-max)")
for (arm, st), rs in by.items():
    k = [[int(r[g]) for g in ("g0", "g1", "g2", "g3")] for r in rs]
    tot = [sum(x) for x in k]; sh = [100 * (x[1] + x[3]) / max(1, sum(x)) for x in k]
    print(f"{arm} | {st} | {len(rs)} | {min(tot)}-{max(tot)} | {min(x[1] for x in k)}-{max(x[1] for x in k)} | "
          f"{min(x[3] for x in k)}-{max(x[3] for x in k)} | {min(sh):.1f}-{max(sh):.1f}")
