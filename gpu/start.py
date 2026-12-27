# start.py -- what Kinmere.exe runs (proofwork/spec-START.md, part B): look at the graphics card, then open a small living world.
# Without options: a lowlands world on the turning globe, running. With options: the viewer, exactly as with viewer.py.
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -E -s -B, from any folder

TABLES = 28   # storage tables the sim binds at once (globe_gpu)


def read_card(p):
    """What card_words.problems wants to know about the card the sim would use, for a first world with settings p."""
    import brain_v2
    import memory_need
    import wgpu
    try:
        ad = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    except RuntimeError:
        ad = None
    if ad is None:
        return None
    name, kind = str(ad.info.get("device", "")), str(ad.info.get("adapter_type", ""))
    same = " ".join(name.lower().split())                             # the two lists may differ in capitals and spaces
    own = [r[1] for r in memory_need.cards() if " ".join(r[0].lower().split()) == same]
    return dict(name=name, kind=kind, int64="shader-int64" in ad.features, atomic64="shader-int64-atomic-all-ops" in ad.features,
                tables=int(ad.limits["max-storage-buffers-per-shader-stage"]),
                binding=min(int(ad.limits["max-storage-buffer-binding-size"]), int(ad.limits["max-buffer-size"])),
                memory=own[0] if own and kind == "DiscreteGPU" else None,   # a built-in card borrows the PC's memory
                need_tables=TABLES,
                # the brains are split over at most four tables; every other table is one piece
                need_binding=max(4 * p.NROWS * p.capacity, 4 * brain_v2.layout_v2()["BW"] * -(-p.capacity // 4)),
                need_memory=memory_need.world_bytes(p, True, True) + memory_need.SPARE)


def tell(title, text):
    """A window with a message; without a screen the text goes to the console."""
    print(text, flush=True)
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, text, parent=root)
        root.destroy()
    except Exception:
        pass


def main():
    options = sys.argv[1:]
    check_only = options == ["--check"]
    try:
        import card_words
        import recipe
        card = read_card(recipe.lowlands_params())
        wrong = card_words.problems(card)
        if check_only:
            print(card)
            print("\n".join(wrong) or "CARD OK")
            return 1 if wrong else 0
        if wrong:
            tell("Kinmere can't start on this PC", "\n\n".join(wrong))
            return 1
        import viewer
        return viewer.main(options, lowlands=not options)
    except Exception as e:
        print(traceback.format_exc(), flush=True)
        tell("Kinmere stopped", "Kinmere stopped with an error:\n\n%s: %s\n\n%s" % (type(e).__name__, e, traceback.format_exc()[-900:]))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
