# test_card_words.py -- the card check in words (proofwork/spec-START.md, part A): every expected text is written by hand.
import sys

BAD = []
GOOD = dict(name="Test Card 9", kind="DiscreteGPU", int64=True, atomic64=True, tables=64, binding=2 * 10**9, memory=8 * 10**9, need_tables=28, need_binding=250 * 10**6, need_memory=1_310_000_000)
NAME = "Your graphics card is Test Card 9."
INT = "It can't count with 64-bit whole numbers, and Kinmere needs that to keep its energy books exact."
TAB = "It allows 16 data tables at once, and Kinmere needs 28."
DRIVER = "A newer driver from the maker of your card may help; otherwise this PC needs another graphics card."
SMALL = "Closing other programs won't change this; a smaller world may fit."


def main():
    import card_words

    def same(what, want, **kw):
        card = dict(GOOD, **kw)
        keep = dict(card)
        got = card_words.problems(card)
        if got != want or card != keep:
            BAD.append(what)
            print("FAIL", what, "\n  got   ", got, "\n  wanted", want)
    same("all well", [])
    same("just enough", [], tables=28, binding=250 * 10**6, memory=1_310_000_000)
    same("memory not known", [], memory=None)
    same("a built-in card is fine", [], kind="IntegratedGPU")
    same("no name, all well", [], name="")
    same("stand-in", [NAME, "Windows offers only a stand-in that runs on the processor, not a real graphics card.", DRIVER], kind="CPU", int64=False, tables=3)
    for a, b in ((False, True), (True, False), (False, False)):
        same("64-bit %s %s" % (a, b), [NAME, INT, DRIVER], int64=a, atomic64=b)
    same("tables", ["Your graphics card did not give its name.", TAB, DRIVER], name="", tables=16)
    same("binding", [NAME, "Its largest single table is 0.1 GB, and the first world needs 0.3 GB.", SMALL], binding=199_999_999)
    same("binding by one byte", [NAME, "Its largest single table is 0.2 GB, and the first world needs 0.3 GB.", SMALL], binding=249_999_999)
    same("memory", [NAME, "It has 1.3 GB of memory, and the first world needs 1.4 GB.", SMALL], memory=1_309_999_999)
    same("memory, exact tenth", [NAME, "It has 0.9 GB of memory, and the first world needs 1.3 GB.", SMALL], memory=999_999_999, need_memory=1_300_000_000)
    same("all of it", [NAME, INT, TAB, "Its largest single table is 0.1 GB, and the first world needs 0.3 GB.", "It has 0.5 GB of memory, and the first world needs 1.4 GB.", DRIVER],
         int64=False, tables=16, binding=134_217_728, memory=536_870_912)
    if card_words.problems(None) != ["Kinmere found no graphics card it can use.", DRIVER]:
        BAD.append("none")
        print("FAIL none", card_words.problems(None))
    print("CARD WORDS OK" if not BAD else "CARD WORDS FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
