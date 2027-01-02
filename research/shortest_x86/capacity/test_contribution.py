import json
import unittest
from . import contribution as c


class ContributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.loads((c.HERE/'contribution-book1.json').read_text())

    def test_coverage(self):
        r=self.report
        rows=r['rows']
        old=json.loads((c.HERE/'sparse-book1.json').read_text())
        self.assertEqual(r['input_sha256'],old['input_sha256'])
        self.assertEqual(rows[0]['sha256'],old['rows'][old['selected']]['sha256'])
        self.assertEqual(len(rows[0]['frozen']),72)
        self.assertEqual(r['selected'],min(range(73),key=lambda i:c.price(rows[i])))
        self.assertEqual(r['best_omission'],min(range(1,73),key=lambda i:c.price(rows[i])))
        self.assertTrue({'0',str(r['selected']),str(r['best_omission'])}<=set(r['verified_seconds']))
        self.assertEqual(r["skip_winner"]["index"], min(range(1,73), key=lambda i:min(rows[i]["skip"])))
        self.assertEqual(sum(len(x["skip"])+len(x["isolated"]) for x in rows),435)
        with self.assertRaises(ValueError):
            c.proof(rows[:-1])
        c.d.lean(c.proof(rows))

    def test_decomposition(self):
        r=self.report
        self.assertEqual(r['contributions'],c.effects(r['rows']))
        for i,x in enumerate(r['contributions']):
            self.assertEqual(x['slot'],i)
            self.assertAlmostEqual(x['direct_bits']+x['feedback_bits'],x['retrained_bits'],places=5)
            self.assertAlmostEqual(sum(x['feedback_by_quarter']),x['feedback_bits'],places=5)
            self.assertAlmostEqual(x['retrained_bits']+x['coding_remainder_bits'],
                                   8*x['stream_bytes'],places=5)
            self.assertEqual(x['total_bytes'],x['stream_bytes']+x['reader_bytes'])

    def test_private_mask(self):
        # Byte 0 sees initial bank 0. Byte 1 sees bank 1 after decoding 1.
        # Input length four gives one byte per loss bin.
        data=bytes([1,2,3,4])
        _,base=c.build(data,72)
        for i in (0,55,56,63,64,71):
            entry=c.build(data,i)
            c.verify(data,entry)
            self.assertAlmostEqual(entry[1]['loss'][0]-base['loss'][0],
                                   base['frozen'][i][0],places=7)
            if i>=64:
                self.assertEqual(base['frozen'][i][0],0)
                self.assertAlmostEqual(entry[1]['loss'][1]-base['loss'][1],
                                       base['frozen'][i][1],places=7)
            elif i>=56:
                self.assertEqual(base['frozen'][i][1],0)
