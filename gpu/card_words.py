# card_words.py -- what is wrong with a graphics card, in plain sentences (proofwork/spec-START.md, part A).
DRIVER = "A newer driver from the maker of your card may help; otherwise this PC needs another graphics card."
SMALLER = "Closing other programs won't change this; a smaller world may fit."
TENTH = 10**8   # a tenth of a GB


def _have(n):
    return "%d.%d GB" % divmod(n // TENTH, 10)


def _need(n):
    return "%d.%d GB" % divmod(-(-n // TENTH), 10)


def problems(card):
    """Sentences for the person at the screen; an empty list means Kinmere can run."""
    if card is None:
        return ["Kinmere found no graphics card it can use.", DRIVER]
    hard, size = [], []
    if card["kind"] == "CPU":
        hard.append("Windows offers only a stand-in that runs on the processor, not a real graphics card.")
    else:
        if not (card["int64"] and card["atomic64"]):
            hard.append("It can't count with 64-bit whole numbers, and Kinmere needs that to keep its energy books exact.")
        if card["tables"] < card["need_tables"]:
            hard.append("It allows %d data tables at once, and Kinmere needs %d." % (card["tables"], card["need_tables"]))
        if card["binding"] < card["need_binding"]:
            size.append("Its largest single table is %s, and the first world needs %s." % (_have(card["binding"]), _need(card["need_binding"])))
        if card["memory"] is not None and card["memory"] < card["need_memory"]:
            size.append("It has %s of memory, and the first world needs %s." % (_have(card["memory"]), _need(card["need_memory"])))
    if not hard and not size:
        return []
    name = "Your graphics card is %s." % card["name"] if card["name"] else "Your graphics card did not give its name."
    return [name] + hard + size + [DRIVER if hard else SMALLER]
