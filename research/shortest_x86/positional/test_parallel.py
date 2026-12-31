import json, sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shortest_x86.positional import parallel as p


class Parallel(unittest.TestCase):
    def test_reserve(self):
        self.assertEqual(
            [p.slots(n, 2) for n in (0, 1151, 1152, 1279, 1280, 4096)],
            [0, 0, 1, 1, 2, 2],
        )
        with patch.object(p, "available", return_value=1000), self.assertRaises(
            MemoryError
        ):
            p.schedule(lambda n: (n, n), ["a"], 1)

    def test_dispatch(self):
        with patch.object(p, "available", return_value=1280):
            r = p.schedule(lambda n: (n, n * n), [3, 1, 2], 2)
        self.assertEqual(r["rows"], [9, 1, 4])

    def test_frontier(self):
        d = {
            name: dict(timing=dict(wall=x, cpu=y))
            for name, x, y in [("a", 1, 3), ("b", 2, 2), ("c", 2, 3)]
        }
        self.assertEqual(p.frontier(d), ["a", "b"])

    def test_traces(self):
        load = lambda n: json.loads((p.H / (n + ".json")).read_text())
        expected = {r["name"]: r["trace"] for r in load("joint")["rows"]}
        for label in ["first", "warm"]:
            report = load(label)
            for method in ["baseline", "vector", "parallel"] + (
                ["parallel_base"] if label == "warm" else []
            ):
                self.assertEqual(
                    [(r["name"], r["trace"]) for r in report[method]["rows"]],
                    list(expected.items()),
                )
                self.assertIn(report[method]["peak"], [1, 2])
        rows = load("vector_price")["rows"]
        self.assertEqual(rows[0]["sha"], load("joint_verified")["elf"])
        self.assertEqual([r["total"] for r in rows], [571248, 571288])
