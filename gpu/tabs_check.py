# tabs_check.py -- the part of "viewer.py --menutest" that checks the two tabs, the two looks and the graphs, in the real window.

import time

import study
import viewer_style as vs


def run(want, v, root, main, pic, face, tabs, skin, shows, mvars, click, do_key, study_list, gcanvas, details_now, says, topbar,
        refresh_graphs, show_says, panel, set_tab, loop):
    def settle():
        loop.words_due = True
        for _ in range(4):
            time.sleep(0.02)
            root.update()

    def all_widgets(w):
        yield w
        for c in w.winfo_children():
            yield from all_widgets(c)

    way = face.way
    want("Kinmere opens on Watch", v.tab == "watch" and tabs.now == "watch" and mvars["tab"].get() == "watch")
    v.show_graphs = v.show_readout = False
    shows["study"].update(graphs=True, says=True)
    v.also_read = True
    made, facts = [], v.details_facts
    v.details_facts = lambda text: made.append(1) or facts(text)
    settle()
    want("Watch makes no text and no graph for Study", not made and not study_list.frame.winfo_manager())
    click("View", "Study tab")
    settle()
    want("the menu opens Study", v.tab == "study" and tabs.now == "study" and mvars["tab"].get() == "study")
    want("Study: list, planet and graphs in one window", study_list.frame.winfo_manager() == gcanvas.winfo_manager() == pic.winfo_manager() == "pack")
    want("Study shows the readout", v.show_readout)
    want("the picture is still the same widget", face.widget is pic and face.way == way and pic.master is main)
    v.details_facts = facts
    study_list.show(details_now())
    want("Study shows every detail", {k: c.cget("text") for k, c in study_list.cells.items()} == {(g, n): x for g, rows in details_now() for n, x in rows})
    v.last_draw = 0.0
    settle()
    words = [gcanvas.itemcget(i, "text") for i in gcanvas.find_all() if gcanvas.type(i) == "text"]
    want("four graphs", sum(any(w.startswith(a[:12]) for w in words) for a in
                            ("creatures alive", "births and deaths", "energy in each step", "speed of the world")) == 4)
    want(f"no number like 8e+07 in a graph {[w for w in words if 'e+' in w]}", not any("e+" in w or "e-0" in w for w in words))
    size = gcanvas.winfo_width, gcanvas.winfo_height
    gcanvas.winfo_width, gcanvas.winfo_height = (lambda: 300), (lambda: 360)    # as in a small window
    study.draw(gcanvas, v, skin)
    tall = float(str(gcanvas.cget("scrollregion")).split()[3])    # yview would ask the real window, which may be high enough
    want("a small window keeps the graphs readable and lets them scroll", gcanvas.kin_bar.winfo_manager() == "place" and tall > 360)
    gcanvas.winfo_height = lambda: 900
    study.draw(gcanvas, v, skin)
    want("no scroll bar where all four fit", not gcanvas.kin_bar.winfo_manager())
    gcanvas.winfo_width, gcanvas.winfo_height = size
    do_key("g")
    want("key g hides the graphs in Study", not v.show_graphs and not gcanvas.winfo_manager())
    do_key("t")
    want("key t hides the readout in Study", not v.show_readout)
    want("without a readout on any tab nothing is read", not (v.show_readout or v.also_read))
    tabs.pick("watch")
    want("a click on a tab opens it", v.tab == "watch" and not study_list.frame.winfo_manager())
    do_key("g")
    want("key g shows the graphs on Watch too", v.show_graphs and gcanvas.winfo_manager() == "pack")
    tabs.pick("study")
    want("each tab remembers its own graphs", not v.show_graphs and not v.show_readout)
    do_key("g")
    do_key("t")
    set_tab("watch")
    want("Watch kept its graphs", v.show_graphs and v.also_read)
    do_key("g")

    # the two looks: every label that is on the window can be read, in both
    for name, before in ((vs.OLD, vs.MODERN), (vs.MODERN, vs.OLD)):
        want("the other look is on", skin.name == before)
        set_tab("study")
        do_key("n")
        do_key("F1")
        do_key("m")
        settle()
        click("View", "1995 look")
        settle()
        want(f"the menu switches to {name}", skin.name == name and mvars["old"].get() == (name == vs.OLD))
        dim = []
        for w in all_widgets(root):
            if w.winfo_class() in ("Label", "Button", "Radiobutton", "Checkbutton", "Entry", "Text") and not any(str(w).startswith(k) for k in skin.kept):
                fg, bg = (("#%04x%04x%04x" % w.winfo_rgb(w.cget(o))) for o in ("foreground", "background"))
                fg, bg = ("#" + c[1:3] + c[5:7] + c[9:11] for c in (fg, bg))
                text = w.cget("text") if w.winfo_class() != "Text" else "x"
                if text and len(text) > 1 and vs.contrast(fg, bg) < 4.5:
                    dim.append((text[:30], fg, bg))
        want(f"{name}: words that can't be read {dim}", not dim)
        want(f"{name}: the picture keeps its own colours", str(pic.cget("background")) in ("black", ""))
        do_key("m")
        do_key("F1")
        if panel[0] is not None and panel[0].winfo_exists():
            panel[0].destroy()
        set_tab("watch")
