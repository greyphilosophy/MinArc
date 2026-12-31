import json
import subprocess
import tempfile
import unittest
from itertools import product
from pathlib import Path
from .search import HERE, BASE, certificate


class QuantTest(unittest.TestCase):
    def test_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "test"
            subprocess.run(
                [
                    "g++",
                    "-O2",
                    "-fsanitize=undefined",
                    "-fno-sanitize-recover=all",
                    HERE / "test.cpp",
                    "-o",
                    exe,
                ],
                check=True,
            )
            subprocess.run([exe], check=True)

    def test_evidence(self):
        rows = json.loads((HERE / "prices.json").read_text())["rows"]
        screen = json.loads((HERE / "screen.json").read_text())
        self.assertEqual(len(screen["prefix"]), 162)
        plans = [None]
        for h, g in product(range(2), (1, 4, 16)):
            p = min(
                (
                    x
                    for x in screen["prefix"]
                    if x["changed"] and x["plan"][5] == h and x["plan"][2] == g
                ),
                key=lambda x: -x["gain"],
            )["plan"]
            plans.append(p)
            if g > 1:
                plans.append([*p[:3], 1, *p[4:]])
        self.assertEqual(
            [x["plan"] for x in screen["full"]], [p for p in plans if p and not p[3]]
        )
        self.assertEqual(
            [(x["plan"], x["columns"]) for x in rows],
            list(product(plans, (True, False))),
        )
        hashes = {}
        for line in (HERE / "decisions.jsonl").read_text().splitlines():
            d = json.loads(line)
            p = d["plan"]
            if p[3]:
                self.assertEqual(hashes[(*p[:3], 0, *p[4:])], d["sha"])
            hashes[tuple(p)] = d["sha"]
        self.assertEqual(list(hashes), list(map(tuple, plans[1:])))
        for x in rows:
            self.assertEqual(x["geo"], 42267)
            self.assertEqual(x["total"], x["main"] + x["packed"] + 42267 + 19102)
        self.assertEqual(min(rows, key=lambda x: x["total"])["sha"], BASE["sha"])
        self.assertEqual(
            (HERE / "Prices.lean").read_text(),
            certificate(rows).replace("RecurrencePrices", "QuantPrices"),
        )

    def test_prior_native_receipt(self):
        receipt = json.loads((HERE.parent / "suffix/native.json").read_text())
        self.assertEqual(receipt["sha"], BASE["sha"])
        self.assertTrue(receipt["native"] and receipt["exact"])
        self.assertEqual((receipt["status"], receipt["size"]), (0, 3141622))
        self.assertEqual(
            receipt["output"],
            "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
        )
