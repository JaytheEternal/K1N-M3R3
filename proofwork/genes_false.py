# genes_false.py -- how often does the reading call an idle gene more than luck? Made-up idle worlds of test_gene_report.py.
import os, sys
from concurrent.futures import ProcessPoolExecutor
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "genes"); sys.path.insert(0, H); os.chdir(H)
SRC = open("test_gene_report.py").read().split("# 1. the sums")[0]
def one(s):
    ns = {}; exec(SRC, ns)
    ns["fake"]("w", 1000 + s, 0.0, 8, n=60000)
    import gene_report as gr
    r = gr.world_read(ns["ROOT"], "w", 2, 8); r.pop("daily"); return r
if __name__ == "__main__":
    import gene_report as gr
    with ProcessPoolExecutor(6) as ex: W = list(ex.map(one, range(24)))
    for k in (2, 4):
        hit = tot = 0
        for a in range(0, 24, k):
            for g in range(10):
                v = gr.verdict(W[a:a + k], g, [x for x in range(10) if x != g]); tot += 5
                hit += sum(q["word"] != "not shown" for q in v)
        print("%d worlds: %d of %d idle readings called" % (k, hit, tot))
