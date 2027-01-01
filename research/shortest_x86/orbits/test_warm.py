import unittest
from . import warm
from .joint import read


class WarmTests(unittest.TestCase):
    def test_independent_updates(self):
        for name in warm.MENU:
            src, _ = warm.render(name)
            self.assertIn('finalP=pred[file>=10]', src)
            self.assertIn('active[j][i]+=(y-pred[j])', src)
            self.assertIn('correction[j?age:0]', src)

    def test_switch(self):
        for group in (0, 1):
            data = read('warm.json')
            for row in data['warm2']['forecast']['rows']:
                row['groups'][group]['ideal_bytes'] += 0.01
            with self.assertRaises(ValueError):
                warm.check(data)
