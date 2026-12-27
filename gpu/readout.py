# readout.py: report the numbers as short sentences, without prediction.
NAMES = [
    "Waste eaters",
    "Grass eaters",
    "Plains eaters",
    "Creatures that eat their own waste",
    "Creatures that eat everything",
]


def _round_half_away(num, den):
    if num <= 0:
        return 0
    return (2 * num + den) // (2 * den)


def _alive_count(total):
    if total < 1000:
        return total
    exp = len(str(total)) - 1
    quantum = 10 ** (exp - 2)
    lower = total // quantum
    rem = total % quantum
    if 2 * rem >= quantum:
        lower += 1
    return lower * quantum


def _time_phrase(gap, day_steps):
    if gap * 8 < 3 * day_steps:
        return "a few hours ago"
    if gap * 4 < 3 * day_steps:
        return "half a day ago"
    if gap * 2 < 3 * day_steps:
        return "a day ago"
    return f"{_round_half_away(gap, day_steps)} days ago"


def _growth_sentence(total, before_total, time_phrase):
    if before_total <= 0:
        return None
    if total >= 2 * before_total:
        tenths = _round_half_away(total * 10, before_total)
        return f"That is {tenths // 10}.{tenths % 10} times as many as {time_phrase}."
    delta = total - before_total
    if delta * 20 >= before_total:
        pct = _round_half_away(delta * 100, before_total)
        return f"That is {pct} % more than {time_phrase}."
    if (before_total - total) * 20 >= before_total:
        pct = _round_half_away((before_total - total) * 100, before_total)
        return f"That is {pct} % less than {time_phrase}."
    return f"That is about the same as {time_phrase}."


def _share_text(count, total, others_live):
    if 200 * count < total:
        return "under 1 %"
    rounded = _round_half_away(count * 100, total)
    if rounded >= 100 and others_live:
        return "over 99 %"
    return f"{rounded} %"


def _trend_suffix(count, before_count, total, before_total):
    grow_gap = 100 * (count * before_total - before_count * total) >= total * before_total
    grow_ratio = 10 * count * before_total >= 11 * before_count * total
    shrink_gap = 100 * (before_count * total - count * before_total) >= total * before_total
    shrink_ratio = 10 * count * before_total <= 9 * before_count * total
    if grow_gap and grow_ratio:
        return " and growing"
    if shrink_gap and shrink_ratio:
        return " and shrinking"
    return " and steady"


def sentences(now, before=None):
    step = now["step"]
    day_steps = now["day_steps"]
    ways = now["ways"]
    if ways is None:   # W8: a world without ways of life
        ways = [0] * 5
        total = now["alive"]
    else:
        total = sum(ways)
    out = [f"Day {step // day_steps + 1}."]
    if total == 0:
        out.append("Nothing is alive.")
        return out
    alive = "1 is alive." if total == 1 else f"{_alive_count(total):,} are alive."
    out.append(alive)
    effective = None
    time_phrase = None
    if before is not None:
        gap = now["step"] - before["step"]
        if gap > 0:
            effective = before
            time_phrase = _time_phrase(gap, day_steps)
    if effective is not None and effective["ways"] is None:
        effective = dict(effective, ways=[0] * 5)
        before_total = before["alive"]
    else:
        before_total = sum(effective["ways"]) if effective is not None else 0
    growth = None
    if effective is not None:
        growth = _growth_sentence(total, before_total, time_phrase)
    if growth is not None:
        out.append(growth)
    living = [(i, ways[i]) for i in range(5) if ways[i] > 0]
    only_way = len(living) == 1
    for i, count in sorted(living, key=lambda item: (-item[1], item[0])):
        name = NAMES[i]
        if only_way:
            out.append(f"{name} are all that is left.")
            continue
        share = _share_text(count, total, True)
        trend = ""
        if effective is not None and before_total > 0:
            trend = _trend_suffix(count, effective["ways"][i], total, before_total)
        out.append(f"{name} are {share}{trend}.")
    if effective is not None:
        for i, count in enumerate(ways):
            if count == 0 and effective["ways"][i] > 0:
                out.append(f"{NAMES[i]} have died out since {time_phrase}.")
    largest = now.get("largest")
    tied = now.get("tied")
    shut = now.get("shut")
    if largest is not None and tied is not None:
        if tied == 0:
            out.append("Nobody is tied to another.")
        else:
            if tied == total:
                out.append("All are tied to others.")
            else:
                share = _share_text(tied, total, True)
                out.append(f"{share[0].upper()}{share[1:]} are tied to others.")
            out.append(f"The largest body has {largest:,} members.")
        if shut:
            out.append("Sharing is off.")
    return out
