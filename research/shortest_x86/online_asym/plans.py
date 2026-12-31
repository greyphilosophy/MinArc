import itertools

MENU = list(
    itertools.product(
        range(5), (10, 12, 14), (22, 25, 28, 31), (False, True), (False, True)
    )
)


def select(rows):
    # Each independent bank competes with its own tied counterfactual.
    result = []
    for bank in range(5):
        eligible = [i for i, p in enumerate(MENU) if p[0] == bank and p[3]]
        i = max(eligible, key=lambda k: rows[k]["saved_bits"])
        tied = MENU[i][:3] + (False, MENU[i][4])
        result.extend([i, MENU.index(tied)])
    return result
