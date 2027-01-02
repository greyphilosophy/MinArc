import json
import unittest
from pathlib import Path
from . import transfer as t


class TransferTests(unittest.TestCase):
    def test_ledger(self):
        here=Path(__file__).parent
        r=json.loads((here/'transfer-book1.json').read_text())
        control=json.loads((here/'saturation-book1.json').read_text())
        self.assertEqual(len(r['rows']),14)
        self.assertEqual(r['cut'],393216)
        self.assertEqual(r['total'],min(min(x['builds'].values()) for x in r['rows']))
        for i,row in enumerate(r['rows']):
            self.assertEqual(row['name'],t.RULES[i%7])
            self.assertEqual((row['experts'],row['width']),t.MODELS[i//7][:2])
            self.assertEqual(row['stream']+row['reader'],row['total'])
            self.assertEqual(min(row['builds'].values()),row['total'])
        for new,old in [(0,0),(7,3)]:
            self.assertEqual(r['rows'][new]['sha256'],control['rows'][old]['sha256'])

    def test_short_input(self):
        with self.assertRaises(ValueError):
            t.search(bytes(32768))
