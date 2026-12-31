import json
from pathlib import Path
import tempfile
import unittest

from .search import HERE, certificate, minimize, pack, search


class GeneratorTests(unittest.TestCase):
    def test_prices(self):
        ledger = json.loads((HERE/'calgary.json').read_text())
        self.assertEqual(certificate(ledger),(HERE/'Prices.lean').read_text())
        ledger['minimum'] += 1
        with self.assertRaises(ValueError):
            certificate(ledger)
        ledger['minimum'] -= 1
        ledger['rows'][0]['packet'] += 1
        with self.assertRaises(ValueError):
            certificate(ledger)
        ledger['rows'].pop()
        with self.assertRaises(ValueError):
            certificate(ledger)

    def test_roundtrip(self):
        # Identical current rows can have different one-byte futures.
        _,states,banks,_ = minimize([(i>>8)&1 for i in range(65536)])
        self.assertEqual(len(states),4)
        model = dict(start=0,states=states,banks=banks,
                     rows=[[(0,1),(255,70000)],[(17,17),(18,1)]])
        with tempfile.TemporaryDirectory() as d:
            result = search(model,Path(d)/'out',[(0,0,0,63),(1,2,2,63),(2,1,3,4095)],('-Oz',))
            self.assertEqual(len(result['rows']),3)
        banks[0] = (3,)*256
        with self.assertRaises(ValueError):
            pack(model)
