from bins import bin_of, split_energy

for total in (0, 1, 7, 100, 65537):
    for n in (1, 3, 8):
        got = split_energy(total, n)
        assert len(got) == n and sum(got) == total, (total, n, got)
        assert max(got) - min(got) <= 1 and got == sorted(got, reverse=True), (total, n, got)
assert bin_of(3 << 16, 8) == 3
assert bin_of((9 << 16) + 5, 8) == 1
assert bin_of(-1, 8) == 7
print('BINS OK')
