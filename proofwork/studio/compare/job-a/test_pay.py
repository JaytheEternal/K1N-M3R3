from pay import pay_all, share
assert pay_all([10, 3], [4, 5], 100) == ([6, 0], 107, 7)
assert share([5, 5, 5], 10) == ([3, 3, 3], 1)
assert share([7, 2], 10) == ([7, 2], 1)
print('PAY OK')
