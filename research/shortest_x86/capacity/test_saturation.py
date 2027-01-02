import json
from pathlib import Path
import unittest

from . import saturation as s


class Tests(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).parent
        self.ledger=json.loads((p/'profiles-book1.json').read_text())
        self.run=json.loads((p/'saturation-book1.json').read_text())

    def test_signals(self):
        signals=self.run['signals']
        self.assertEqual(len(signals),24)
        self.assertEqual(s.compare(signals,self.ledger),self.run['forecast'])
        self.assertTrue(all(1 <= r['rank'] <= 256 for r in signals))

    def test_ledger(self):
        rows=self.run['rows']
        self.assertEqual(len(rows),len(s.menu()))
        for plan,r in zip(s.menu(),rows):
            self.assertEqual(str(plan),r['name'])
            self.assertEqual(r['reader']+r['stream'],r['total'])
            self.assertEqual(min(r['builds'].values()),r['total'])
            if plan[4]:
                self.assertEqual(len(r['decisions']),768771//plan[4])
                self.assertFalse(set(r['decisions'])-set('WN'))
        self.assertEqual(rows[0]['stream'],sum(r[-1] for r in self.ledger['carried_bytes']))
        old=json.loads(Path(__file__).with_name('diversity-book1.json').read_text())
        self.assertEqual(rows[3]['sha256'],old['rows'][old['selected']]['sha256'])
