"""book.py - add or remove OUR line in the shared GPU booking file (keeps its UTF-8 BOM + CRLF).
Usage: python -B tools/book.py add "Claude-Project: Kinmere | <model> | <since, stamp.py> | <end> | <why>"
       python -B tools/book.py del "<unique text from our line>"
For runs WITHOUT the job wrapper (plain sim/GPU tests); run-job*.ps1 books by itself. Own line only."""
import sys
bf = r"<DEV-ROOT>\Documents\Claude-Handoffs\GPU-BOOKING.md"
t = open(bf, "rb").read().decode("utf-8")
if t.startswith("\ufeff"): t = t[1:]
lines = [l for l in t.split("\r\n") if l != ""]
if sys.argv[1] == "add": lines.append(sys.argv[2])
else: lines = [l for l in lines if sys.argv[2] not in l]
open(bf, "wb").write(("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8"))
print("\n".join(lines))
