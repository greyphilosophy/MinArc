import json
import unittest

from compact_check import check
from optimality import check_claim
from search import HERE


class Claims(unittest.TestCase):
    def test_all_ledgers(self):
        for name in ('prediction','discovery','object','sequence','grammar','compact',
                     'invent','inherit','residual'):
            with self.subTest(name=name):
                report=json.loads((HERE/(name+'.json')).read_text())
                claim=check_claim(report)
                self.assertEqual(claim['status'],'incumbent')
                self.assertEqual(claim['upper_bound_bytes'],report['bytes'])
                self.assertIsNone(claim['lower_bound_bytes'])
                self.assertIsNone(claim['optimality_gap_bytes'])

    def test_unproved_claims(self):
        for key,value in [('status','certified_minimum'),('lower_bound_bytes',698472),
                          ('optimality_gap_bytes',0),('universe','six rows'),
                          ('target_sha256','0'*64),('upper_bound_bytes',698471),
                          ('image_sha256','0'*64),('measured_count',7)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                report=json.loads((HERE/'compact.json').read_text())
                report['optimality'][key]=value
                check(report)

    def test_top_level_override(self):
        report=json.loads((HERE/'compact.json').read_text())
        report['certified_minimum']=report['bytes']
        with self.assertRaises(ValueError):
            check(report)
