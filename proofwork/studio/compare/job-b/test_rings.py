from rings import runs, unruns
assert runs([1, 1, 2]) == [(0, 2, 1), (2, 1, 2)]
assert runs([1, 2, 1]) == [(1, 1, 2), (2, 2, 1)]
assert runs([]) == []
assert unruns([(1, 1, 2), (2, 2, 1)], 3) == [1, 2, 1]
print('RINGS OK')
