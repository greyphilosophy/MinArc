import json, unittest, copy
from pathlib import Path
from itertools import product


def read():
    return json.loads(Path(__file__).with_name("results.json").read_text())


def gates(r):
    rows = r["loader"]["rows"]
    w = rows[r["loader"]["winner"]]["size"]
    data = [r[k] for k in ("Calgary", "Canterbury")]
    return dict(
        executable_target=w <= 571000,
        signed_two_average=r["policy"][2] == "-1"
        and int(r["policy"][0]) < int(r["policy"][1]),
        alternative=all(
            row["size"] < min(row["reference"]["total"], row["fixed"]["total"])
            for row in data
        ),
    )


class Acceptance(unittest.TestCase):
    def test_domain(self):
        r = read()
        b = r["base"]
        loader = r["loader"]
        self.assertEqual(loader["base"], b["sha"])
        self.assertEqual(loader["inner"], b["inner"])
        self.assertEqual(b["sha256"], r["Calgary"]["sha"])
        self.assertEqual(
            b["total"],
            sum(b[k] for k in ("loader", "packed", "main", "side", "geo", "pic")),
        )
        rows = loader["rows"]
        self.assertEqual(
            [(v["short"], v["shared"], v["zeros"]) for v in rows],
            list(product([False, True], range(3), range(5))),
        )
        for v in rows:
            self.assertEqual(
                v["size"],
                b["total"] - int(v["short"]) - [0, 2, 3][v["shared"]] - v["zeros"],
            )
        self.assertEqual(rows[loader["winner"]]["size"], min(v["size"] for v in rows))
        self.assertLess(rows[loader["winner"]]["size"], 571670)

    def test_training(self):
        r = read()
        trials = [s.split() for s in r["training"]]
        self.assertEqual(len(trials), 64)
        self.assertEqual(set(t[2] for t in trials), {"-1", "0", "1"})
        self.assertEqual(min(trials, key=lambda t: float(t[5]))[:5], r["policy"])

    def test_packets(self):
        r = read()
        for corpus in ("Calgary", "Canterbury"):
            row = r[corpus]
            for k in ("fixed", "reference", "learned"):
                v = row[k]
                self.assertEqual(v["header"], 26 if k == "learned" else 5)
                self.assertEqual(v["body"] + v["header"], v["total"])
            self.assertEqual(row["size"], row["learned"]["total"])
        self.assertTrue(gates(r)["alternative"])
        for corpus in ("Calgary", "Canterbury"):
            broken = copy.deepcopy(r)
            broken[corpus]["size"] = broken[corpus]["reference"]["total"]
            self.assertFalse(gates(broken)["alternative"])

    def test_target_boundary(self):
        r = read()
        for size in [571000, 571001]:
            r["loader"]["rows"][r["loader"]["winner"]]["size"] = size
            self.assertEqual(gates(r)["executable_target"], size == 571000)


if __name__ == "__main__":
    checks = gates(read())
    print(json.dumps(checks, indent=2))
    raise SystemExit(not all(checks.values()))
