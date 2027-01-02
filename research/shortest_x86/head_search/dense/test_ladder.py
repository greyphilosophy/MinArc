import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .ladder import BASE, GRID, HERE, N, UNIT, render

prices = json.loads((HERE / "prices.json").read_text())
rows = json.loads((HERE / "replay.json").read_text())


class Ladder(unittest.TestCase):
    def test_sources_and_prices(self):
        def check(layouts, length):
            self.assertEqual(
                [(c["columns"], c["key"]) for c in layouts],
                [(b, k) for b in (True, False) for k in (0, 87)],
            )
            for c in layouts:
                self.assertEqual(c["projected_total"], length + 61369 + c["packed"])

        check(prices["control"], 492914)
        self.assertEqual(set(prices["models"]), set(GRID))
        for n in GRID:
            entry = prices["models"][n]
            self.assertEqual(
                hashlib.sha256(render(n)[0].encode()).hexdigest(), entry["source"]
            )
            check(entry["cross"], rows[n]["filtered"])
            self.assertEqual(entry["prefix_test"]["musl_mismatches"], 0)
            self.assertGreater(entry["prefix_test"]["glibc_mismatches"], 0)
        m = prices["matched"]
        self.assertEqual(m["events"], N)
        for k in ("raw", "long20"):
            self.assertEqual([g["coded"] for g in m[k]["groups"]], [15875936, 2138496])
        check(m["layouts"], m["long20"]["main"])
        self.assertEqual(min(c["projected_total"] for c in m["layouts"]), 570626)

    def test_receipts(self):
        self.assertEqual(list(rows), ["oracle12", *GRID, "combined"])
        lean = (HERE / "Ladder.lean").read_text()
        for n, r in rows.items():
            g = r["gain"]
            self.assertEqual(r["charge"] + g, BASE + r["harm"])
            self.assertEqual(r["floor"], (BASE - g + UNIT - 1) // UNIT)
            self.assertLessEqual(r["floor"], r["replay"])
            if n != "oracle12":
                self.assertIn(str((g, r["floor"], r["replay"])), lean)

    def test_overlap(self):
        for name in ("w32_fixed", "w32_progressive"):
            with tempfile.TemporaryDirectory() as tmp:
                w = Path(tmp)
                src, trie = render(name)
                (w / "adaptive_expert.h").write_text(src)
                (w / "backoff.h").write_text(trie)
                subprocess.run(
                    [
                        "g++",
                        "-std=c++17",
                        "-I",
                        w,
                        HERE / "test_cell.cpp",
                        "-o",
                        w / "check",
                    ],
                    check=True,
                )
                subprocess.run([w / "check"], check=True)
