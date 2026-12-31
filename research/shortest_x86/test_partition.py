import json
import unittest

import partition as mod
from partition_boot import reorder, REFERENCE

class PartitionTests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((mod.HERE/'partition.json').read_text())

    def test_all_menus(self):
        costs=mod.prices(self.report)
        self.assertEqual(len(costs),189)
        self.assertEqual(min(costs),self.report['certificate']['minimum'])
        self.assertIn(572849,costs)
        self.assertLess(min(costs),572849)
        self.assertEqual(min(costs[:84]),1097728)

    def test_pr56(self):
        base,patch=self.report['partition']['tiers']
        self.assertEqual(base['output'],patch['output'])
        self.assertEqual(base['page']-patch['page'],686)
        self.assertEqual(patch['reader']-base['reader'],663)
        self.assertEqual(base['total']-patch['total'],23)

    def test_no_free_metadata(self):
        self.report['partition']['header']=0
        with self.assertRaises(ValueError):
            mod.prices(self.report)

    def test_missing_recipe(self):
        self.report['partition']['rows'].pop(1)
        with self.assertRaises(ValueError):
            mod.prices(self.report)

    def test_wrong_target(self):
        self.report['transfer']['output']=REFERENCE
        with self.assertRaises(ValueError):
            mod.prices(self.report)

    def test_loader_omission(self):
        self.report['transfer']['rows'][0]['total']-=1
        with self.assertRaises(ValueError):
            mod.prices(self.report)

    def test_transpose(self):
        data=bytes(i%251 for i in range(4800))
        for w in mod.WIDTHS:
            self.assertEqual(reorder(reorder(data,w),len(data)//w),data)

    def test_recipe_encoding(self):
        choices=list(mod.recipes((4,8)))
        self.assertEqual(len(set(map(mod.fields,choices))),42)
        for cfg in choices:
            mode,s,w,order,delta,shared=cfg
            packet=mod.fields(cfg)
            self.assertEqual(packet[:4],bytes([mode,order,delta,shared]))
            self.assertEqual(int.from_bytes(packet[4:6],'little'),s)
            self.assertEqual(int.from_bytes(packet[6:8],'little'),w)

if __name__=='__main__':
    unittest.main()
