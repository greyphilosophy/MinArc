import unittest
import intermediate as ir

class Intermediate(unittest.TestCase):
    def test_invalid_and_boundaries(self):
        with self.assertRaises(ValueError):
            ir.observe(b'bad',2)
        a=ir.observe(bytes([0,0,0,1, 0,0,1,1]),2)
        self.assertEqual(a,ir.observe(bytes([17,0,0,1, 42,0,1,1]),2))
        self.assertNotEqual(a,ir.observe(bytes([0,0,0,1, 0,0,0,1]),2))

    def test_complete_price(self):
        k=(b'a',b'b')
        same=(k, b'side', b'geo', b'pic')
        other=(k, b'SIDE', b'geo', b'pic')
        rows=[(same,100),(same,80),(other,75),(other,75)]
        self.assertEqual(ir.reduce_paths(rows),([1,2],2))
        with self.assertRaises(ValueError): ir.reduce_paths([])

    def test_complete_ledger(self):
        import json
        from copy import deepcopy
        report=json.loads((ir.HERE/'intermediate_results.json').read_text())
        self.assertEqual(ir.audit(report)['minimum'],571338)
        for change in [lambda r:r['rows'].pop(),
                       lambda r:r['rows'][0].__setitem__(4,1),
                       lambda r:r['paths'][0].__setitem__('side','different'),
                       lambda r:r['paths'][2].__setitem__('omitted',0),
                       lambda r:r['rows'][64].__setitem__(4,571340),
                       lambda r:r.update(selected=[63]),
                       lambda r:r.update(winner=47)]:
            altered=deepcopy(report)
            change(altered)
            with self.assertRaises(ValueError): ir.audit(altered)
