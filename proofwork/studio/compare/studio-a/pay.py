def pay_all(energy, costs, field):
    paid = 0
    new_energy = []
    for e, c in zip(energy, costs):
        p = min(e, c)
        new_energy.append(e - p)
        paid += p
    return new_energy, field + paid, paid


def share(requests, have):
    total = sum(requests)
    if total <= have:
        grants = list(requests)
    else:
        grants = [r * have // total for r in requests]
    return grants, have - sum(grants)
