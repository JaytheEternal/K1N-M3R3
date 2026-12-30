# test_rewind_exact.py -- needs the graphics card: the rewind history on the card, on small full worlds.
"""Real card, small full worlds: with the card history the world is the same, and going back brings back the same world, dead places too."""
import sys, os; sys.path.insert(0, os.getcwd()); import kin_tmp; kin_tmp.use()
import full_world as fw, rewind, rewind_card, time
bad = 0
def check(name, diff):
    global bad; bad += bool(diff); print("FAIL" if diff else "OK  ", name, diff or "", flush=True)
for kw in (dict(), dict(bonds=False), dict(genes=False), dict(land=False)):
    plain, w = fw.world(**kw), fw.world(**kw); h, seen = rewind_card.CardHistory(), {}
    old, sn = fw.world(**kw), rewind.Snaps()
    for k in range(9):
        for x in (plain, w, old): fw.run(x, 25)
        if k < 7:
            h.take(w); sn.take(old); seen[w.t] = fw.state(w); A, B = h.items[-1], sn.items[-1]
            miss = [n for n in B.arrays if not (A.has(n) and A.get(n).dtype == B.get(n).dtype and A.get(n).shape == B.get(n).shape and (A.get(n) == B.get(n)).all())]
            if miss or not h.on_card: check("point %d equals Snap's" % w.t, miss or ["not on card"])
    end = fw.state(w)
    check("%s births, %d points: world as without history" % (sum(e[3] for s in h.items for e in s.undo.entries), len(h)), fw.same(end, fw.state(plain)))
    for _ in range(4):
        t = h.rewind(w); check("back to %d" % t, fw.same(fw.state(w), seen[t]))
    fw.run(w, 225 - w.t); check("run on to 225 again", fw.same(fw.state(w), end))
    t = h.rewind(w); check("back once more to %d" % t, fw.same(fw.state(w), seen[t]))
    limit, h.limit = h.limit, lambda world: None
    fw.run(w, 30); h.take_smooth(w); s1 = fw.state(w); fw.run(w, 30); check("the old way took over: %d point" % len(h), [] if len(h) == 1 and not h.on_card else ["no"])
    h.rewind(w); check("old way back", fw.same(fw.state(w), s1)); h.limit = limit; fw.run(w, 10); h.take_smooth(w); check("and the card again", [] if h.on_card and len(h) == 1 else ["no"])
    h.clear(); check("clear leaves nothing", [] if h.card_bytes() == 0 else [h.card_bytes()])
print("EXACT OK" if not bad else "EXACT FAILED %d" % bad)
