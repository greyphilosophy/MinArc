import json
import unittest
from .recurrent import HERE, bounds, rank, residue, payload_floor, P


class TestRecurrent(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((HERE/'recurrent.json').read_text())

    def test_dyadic(self):
        self.assertEqual(2*residue(-.5)%P,P-1)
        self.assertEqual(rank([[0,1,0],[1,0,0],[2,3,0]]),2)
        self.assertEqual(rank([[0,0],[0,0]]),0)

    def test_boundaries(self):
        result = bounds(self.rows,8,0,0,[63,64],[7,8])
        self.assertEqual(result['coordinates_for_behavior'],3)
        self.assertEqual([r['probe_excluded'] for r in result['widths']],[True,False])
        self.assertEqual([r['full_head_excluded'] for r in result['speeds']],[True,False])
        with_side = bounds(self.rows,8,22,16,[48],[8])
        self.assertEqual(with_side['coordinates_for_behavior'],0)
        self.assertEqual(with_side['probe_width'],48)
        self.assertEqual(with_side['unrestricted_archive'],'unknown')

    def test_trace(self):
        self.assertEqual(self.rows['byte_ranks'].index(8)+1,9)
        self.assertEqual(self.rows['checkpoints'][7],[128,64,58])
        self.assertGreater(self.rows['separated'],2**21)
        self.assertLessEqual(self.rows['separated'],self.rows['distinct'])
        self.assertEqual(self.rows['stream']['min_states'],12)
        self.assertEqual(sum(self.rows['stream']['excluded_tails']),3946712)

    def test_discounts(self):
        # A single state can give at most two length-32 words a discount
        # at level one. Charge them to multiplicities seven and five.
        self.assertEqual(payload_floor([0,7,12,15,16],1)[:2],[4,0])
