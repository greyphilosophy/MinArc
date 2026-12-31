from pathlib import Path


def mask(dim):
    rows = [
        line.split()
        for line in Path("scores").read_text().splitlines()
        if line.startswith(str(dim) + " ")
    ]
    return sum(
        1 << int(k)
        for _, k, n, soft, hard, *rest in rows
        if 0.25 * float(soft) + 0.75 * float(hard) > 0
    )


a, b = mask(18), mask(19)
print("row 1 20", a, "0 0 0.5")
print("feature 1 21", b, "0 0 0.5")
print("both 2 20", a, "0 1 0.5 21", b, "0 1 0.5")
print("bothOrder 3 20", a, "0 1 0.5 21", b, "0 1 0.5 1 0 1 0 1.5")
