import json
import unittest
from itertools import product
from .region import Family, screen
from .search import HERE


class RegionTest(unittest.TestCase):
    def test_interval(self):
        for price, gain, floor, base, budget in product(
                range(6), range(6), range(4), range(10), range(32)):
            family = Family(2, 12, 3, 2, price, floor, base, gain)
            widths = [n for n in range(2, 13)
                      if 5 + price*n + max(floor, base-gain*n) < budget]
            self.assertEqual(family.region(budget),
                             (min(widths), max(widths)) if widths else None)

    def test_screen(self):
        rows = json.loads((HERE / "screen.json").read_text())["prefix"]
        lookup = {tuple(x["plan"]): x for x in rows}

        def probe(plans, count):
            self.assertEqual(len(plans), 135)
            return [lookup[p] for p in plans]

        self.assertEqual(json.loads(json.dumps(screen(list(lookup), probe, 524288))), rows)

    def test_jobs(self):
        from .region import training_jobs
        menu = {"small": Family(0, 100, 12, 8, 3, 60, 100, 7),
                "large": Family(0, 100, 15, 8, 3, 60, 100, 7)}
        self.assertEqual(list(training_jobs(menu, 100)), [("small", 6)])
