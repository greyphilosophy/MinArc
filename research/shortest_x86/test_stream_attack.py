import json
import unittest
from stream_attack import HERE, audit


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((HERE/'stream_attack.json').read_text())

    def test_report(self):
        self.assertEqual(audit(self.report),572220)

    def test_omitted_overhead(self):
        self.report['linked'][0]['loader']=0
        with self.assertRaises(ValueError):
            audit(self.report)

    def test_calibration(self):
        self.report['screen'][3][-1]-=1
        with self.assertRaises(ValueError):
            audit(self.report)

    def test_replay(self):
        self.report['replay']['sha']='bad'
        with self.assertRaises(ValueError):
            audit(self.report)

    def test_marker(self):
        for ctx in range(20):
            marker=128+ctx
            self.assertFalse(0<=marker-33<95)
            self.assertEqual(marker-128,ctx)
        for col in range(101):
            for ctx in range(20):
                self.assertLess(col//2*32+ctx,2048)
