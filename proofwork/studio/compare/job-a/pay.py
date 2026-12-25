def pay_all(energy, costs, field):
    paid = 0
    new_energy = []
    for i in range(len(energy)):
        pay = min(costs[i], energy[i])
        new_energy.append(energy[i] - pay)
        paid += pay
    return new_energy, field + paid, paid


def share(requests, have):
    total = sum(requests)
    if total <= have:
        grants = list(requests)
    else:
        grants = [r * have // total for r in requests]
    return grants, have - sum(grants)
