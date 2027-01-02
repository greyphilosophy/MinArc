import json
from pathlib import Path
import unittest
from . import competition as c


class CompetitionTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(Path(__file__).with_name('competition-book1.json').read_text())
        self.rows = self.report['rows']

    def test_minimum(self):
        index, _ = c.certificate(self.rows)
        self.assertEqual(index, self.report['winner'])
        self.assertEqual(self.rows[index]['total'], 239496)
        self.assertEqual(min(r['total'] for r in self.rows if r['plan'][1]), 239934)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            c.certificate(self.rows[:-1])

    def test_reader_cost(self):
        self.rows[0]['reader'] -= 1
        with self.assertRaises(ValueError):
            c.certificate(self.rows)

    def test_roundtrip(self):
        data = bytes(range(256)) * 2
        for plan in ((60, 1, False), (63, 8, True)):
            blob, row = c.measure(data, plan)
            with c.tempfile.TemporaryDirectory() as tmp:
                image = Path(tmp) / 'image'
                c.dual.standalone.write(image, blob)
                self.assertEqual(len(blob), row['total'])
                c.dual.replay(image, data)
