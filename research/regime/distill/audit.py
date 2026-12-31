"""Check the recorded search and, optionally, the saved ELF."""

from pathlib import Path
import argparse
import hashlib
import itertools
import json

HERE = Path(__file__).resolve().parent
WINNER = "e9428e167754d4bf410501e739cb187721fa7e63b4ab526a5ff82f4e3a0e6faf"


def require(value, label):
    if not value:
        raise ValueError(label)


def read(path):
    return json.loads((HERE / path).read_text())


def mask(dim, weight):
    rows = [
        line.split()
        for line in (HERE / "scores").read_text().splitlines()
        if line.startswith(str(dim) + " ")
    ]
    require([int(row[1]) for row in rows] == list(range(dim - 2)), "gradient dimension")
    return sum(
        1 << int(k)
        for _, k, n, t, h, *_ in rows
        if weight * float(t) + (1 - weight) * float(h) > 0
    )


def check(links, layouts, replay, elf=None):
    prior = read("../switching/run3/linked.json")
    require(links["build-control"]["sha"] == prior["sha"], "changed control")
    for weight, expected in read("weights.json").items():
        require(mask(18, float(weight)) == expected, "row mask")
    for dim, expected in ((18, 15387), (19, 103617)):
        require(mask(dim, 0) == mask(dim, 0.25) == expected, "mask ablation")
    totals = {}
    for group in ("control", "fit", "masks", "ablate", "steep"):
        plans = (HERE / (group + ".plan")).read_text().splitlines()
        logs = (HERE / (group + ".log")).read_text().splitlines()
        require(len(plans) == len(logs), "incomplete replay")
        for plan, line in zip(plans, logs):
            name, main, kl, cpu = line.split()
            label, n, *params = plan.split()
            require(
                name == label and name not in totals and len(params) == 5 * int(n),
                "plan mismatch",
            )
            rules = [
                list(map(float, params[i : i + 5])) for i in range(0, len(params), 5)
            ]
            r = links["build-" + name]
            require(
                r["rules"] == rules and r["main"] == int(main), "measurement mismatch"
            )
            require(
                r["total"]
                == sum(
                    r[k] for k in ("main", "side", "geo", "pic", "loader", "packed")
                ),
                "accounting",
            )
            require(
                all(r[k] == prior[k] for k in ("side", "geo", "pic", "loader")),
                "fixed costs",
            )
            totals[name] = r["total"]
    require(len(links) == len(totals) == 17, "candidate count")
    winner = min(totals, key=totals.get)
    require(winner == replay["name"] == "twice", "selection")
    best = links["build-" + winner]
    require(
        layouts["base"] == best["sha"] and layouts["inner"] == best["inner"],
        "loader input",
    )
    rows = layouts["rows"]
    require(
        [(r["short"], r["shared"], r["zeros"]) for r in rows]
        == list(itertools.product([False, True], range(3), range(5))),
        "layout domain",
    )
    for r in rows:
        require(
            r["size"]
            == best["total"] - r["short"] - [0, 2, 3][r["shared"]] - r["zeros"],
            "layout size",
        )
    require(
        min(r["size"] for r in rows)
        == replay["bytes"]
        == rows[layouts["winner"]]["size"]
        == 571350,
        "layout selection",
    )
    require(
        replay["length"] == 3141622
        and replay["input_sha"] == read("../switching/run3/replay.json")["output"],
        "Calgary reconstruction",
    )
    require(replay["sha"] == layouts["sha"] == WINNER, "ELF digest")
    if elf is not None:
        require(
            len(elf) == replay["bytes"] and hashlib.sha256(elf).hexdigest() == WINNER,
            "external ELF",
        )
    return replay["bytes"]


def audit(elf=None):
    return check(
        read("links.json"),
        read("build-twice/compact.json"),
        read("build-twice/verified.json"),
        elf,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("elf", type=Path, nargs="?")
    args = parser.parse_args()
    size = audit(args.elf.read_bytes() if args.elf else None)
    print(
        "Checked 17 builds and 30 layouts. Minimum",
        size,
        "bytes. Below 571000?",
        size < 571000,
    )
