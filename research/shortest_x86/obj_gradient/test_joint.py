import json
import unittest
from .prices import EVIDENCE, PROOF, check, proof, interaction, audit


class JointTests(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads(EVIDENCE.read_text())['rows']

    def test_prices(self):
        self.assertEqual(proof(self.rows),PROOF.read_text())
        best=check(self.rows)
        self.assertEqual((best['plan'],best['total']),(38,569118))
        self.assertEqual(493002-best['main'],181)
        self.assertEqual(best['packed']-14768,160)

    def test_factorial(self):
        for start in (1,17):
            block=self.rows[start:start+16]
            self.assertEqual(interaction(block,'total'),
                             interaction(block,'main')+interaction(block,'packed'))
        self.assertGreater(min(r['total'] for r in self.rows[1:33]),569139)

    def test_replay_binding(self):
        data=json.loads(EVIDENCE.read_text())
        audit(data)
        data['native']['38']['sha']=data['native']['31']['sha']
        with self.assertRaisesRegex(ValueError, 'standalone'):
            audit(data)

    def test_mutation(self):
        for key in ('main','packed','total','plan','network_arrays'):
            with self.subTest(key=key):
                edited=[dict(r) for r in self.rows]
                edited[16][key]+=1
                with self.assertRaises(ValueError):
                    check(edited)
        with self.assertRaises(ValueError):
            check(self.rows[:-1])
