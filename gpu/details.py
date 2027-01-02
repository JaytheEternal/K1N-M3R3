# details.py -- the viewer's words: the one sentence on top, and the groups of the Details window.
# Standard library and readout.py only: no window, no world. Every value is passed in; nothing is made up here.

import readout


def clock(step, day_steps):
    """(day, "HH:MM"): the day counted from the start of the world, and the planet's clock."""
    minutes = step % day_steps * 1440 // day_steps
    return step // day_steps + 1, f"{minutes // 60:02d}:{minutes % 60:02d}"


def change(alive, step, day_steps, before):
    """"12 % more than a day ago" in the readout's own words, or "" when nothing older is known."""
    if not before or not before["alive"] or step <= before["step"]:
        return ""
    words = readout._growth_sentence(alive, before["alive"], readout._time_phrase(step - before["step"], day_steps))
    return words[len("That is "):-1]


def top_line(f):
    """The one sentence on top. f: step, day_steps, paused, alive (None: not counted yet), and before, an older
    reading (step, alive) of the same world or None. f is None while no world is open."""
    if f is None:
        return "No world is open right now."
    day, time = clock(f["step"], f["day_steps"])
    alive, paused = f["alive"], f["paused"]
    start = f"The world is paused at {time} on day {day}" if paused else f"It is {time} on day {day}"
    if alive is None:
        return start + "."
    if alive == 0:
        return start + ", and nothing is alive."
    count = "1 creature" if alive == 1 else f"{readout._alive_count(alive):,} creatures"
    grown = change(alive, f["step"], f["day_steps"], f["before"])
    text = f"{start}, with {count} alive" if paused else f"{start}, and {count} {'is' if alive == 1 else 'are'} alive"
    return text + (f", {grown}." if grown else ".")


def window_title(f):
    """The window's title: which world this is, and where it has got to.
    f: kind, N, seed, step, day_steps, paused, alive (None: not counted
    yet), or None while no world is open. Made from numbers the viewer
    already has, so it costs no reading of the world."""
    if f is None:
        return "Kinmere: no world open"
    day, _time = clock(f["step"], f["day_steps"])
    alive = "" if f["alive"] is None else f", {f['alive']:,} alive"
    return (f"Kinmere: {f['kind']} world, size {f['N']:,}, seed {f['seed']:,}, "
            f"day {day:,}{alive}, {'paused' if f['paused'] else 'running'}")


def rest(sentences):
    """The readout without what the top line already says: the day, the number alive and its change."""
    n = 2
    if len(sentences) > n and sentences[n].startswith("That is "):
        n += 1
    return sentences[n:]


def message(busy, status, new_world_error):
    """(text, is it a problem) of the message line. busy is the save that waits or runs; it goes before the last
    message, and a new world that failed is said beside either."""
    parts = [f"NEW WORLD FAILED: {new_world_error}"] if new_world_error else []
    parts += [busy or status] if busy or status else []
    shown = busy or status
    bad = bool(new_world_error) or shown.split(":")[0].endswith("FAILED") or shown.startswith(("STOPPED", "not saved")) \
        or shown.startswith(("fast picture failed", "the card could not"))
    return "   ".join(parts), bad


GOOD_NEWS_S = 8     # seconds a message without a problem stays


def over(text, bad, seconds):
    """Whether the message line has shown this long enough. A problem stays until something newer replaces it, and
    work that still goes on ("saving a.kin...", "loading...") until it is done."""
    return not bad and "..." not in text and seconds >= GOOD_NEWS_S


def _steps(n):
    return f"{n:,} step" if n == 1 else f"{n:,} steps"


def groups(f):
    """[(group, [(name, value)])] for the Details window: everything the old bar showed, in plain words."""
    world = [("Day and time", f["clock"]),
             ("Steps so far", f"{f['step']:,}"),
             ("Sunlight setting", f"{f['sun']:,.10g} units of energy a step"),
             ("Size setting", f"{f['N']:,}"),
             ("Most it can hold", f"{f['capacity']:,} creatures")]
    if f["headroom"] is not None:
        world.append(("Number safety", f"the largest number can still grow {f['headroom']:,} times"))
    ledger = f["ledger"]                            # None: no step has run since this world was opened
    waiting = "no step has run yet"
    creatures = [("Alive now", "not counted yet" if f["alive"] is None else f"{f['alive']:,}"),
                 ("Born in the last step", f"{ledger['births']:,}" if ledger else waiting),
                 ("Died in the last step", f"{ledger['deaths']:,}" if ledger else waiting)]
    speed = "as fast as it can" if f["speed"] is None else _steps(f["speed"]) + " a second"
    machine = [("World", "paused" if f["paused"] else "running"),
               ("Speed asked for", speed),
               ("Speed reached", f"{f['steps_s']:,.1f} steps a second"),
               ("Pictures", "hidden" if f["pictures_s"] is None else f"{f['pictures_s']:,.0f} a second"),
               ("Pictures drawn by", "the graphics card" if f["painter"] == "gpu" else "the processor"),
               ("Rewind can go back", "off" if f["rewind"] is None else _steps(f["rewind"])),
               ("Energy error", f"{ledger['error']:,}" + (" (all energy is accounted for)" if ledger["error"] == 0
                                else " (it should be 0)") if ledger else waiting)]
    picture = [("Look", "the world" if f["look"] == "world" else "the data"),
               ("Colours show", {"way": "way of life", "size": "body size"}[f["colour"]]) if f["look"] == "world"
               else ("Hue", f["hue"]),
               ("Zoom", f"{f['zoom']:.1f} times"),
               ("Ground brightness", "full" if f["dim"] == 1.0 else f"{f['dim']:g} of full")]
    if f["view"] == "sphere":
        picture.append(("Turns by itself", "yes" if f["rotating"] else "no"))
    out = [("The world", world), ("The creatures", creatures), ("This computer", machine), ("The picture", picture)]
    if f["message"]:
        out.append(("Messages", [("Latest", f["message"])]))
    return out
