import unittest
import transform_classes as t

class Tests(unittest.TestCase):
    def test_minima(self):
        self.assertEqual(t.minima([(b'B',8),(b'B',8),(b'B',7),(b'A',9),(b'A',10)]),{b'B':2,b'A':3})
    def test_guard(self):
        self.assertFalse(t.safe(65535,65536))
        self.assertTrue(t.safe(65536,131071))

    def test_observation(self):
        tail=bytes(37781+3+18275)
        a=dict(main=1,side=2)
        b=dict(main=2,side=1)
        self.assertEqual(t.stream_key(b'first'+tail,a),t.stream_key(b'second'+tail,a))
        self.assertNotEqual(t.stream_key(tail,a),t.stream_key(tail,b))
        self.assertNotEqual(t.stream_key(tail,a),t.stream_key(tail[:-1]+b'x',a))
        with self.assertRaises(ValueError):t.stream_key(tail[1:],a)

    def test_untrusted(self):
        with self.assertRaises(ValueError):list(t.candidates(bytes(571740),t.load_inputs()[0]))

    def test_whole_cost(self):
        self.assertEqual(t.minima([(1,7+8),(1,10+1),(2,10+2),(2,2+15)]),{1:1,2:2})
        self.assertEqual(t.minima([(0,2),(0,2)]),{0:0})
