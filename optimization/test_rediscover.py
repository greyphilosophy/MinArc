import random
import unittest
from optimization import rediscover as r


class DiscoveryTests(unittest.TestCase):
    def test_losing_parents(self):
        data = bytearray(random.Random(91).randbytes(79))
        for i in range(79, 12000):
            data.append((3*data[i-37] - data[i-79]) % 256)
        result = r.search(bytes(data))
        self.assertEqual(result['program'][0], ((37, 3), (79, -1)))
        self.assertLess(result['bytes'], result['single'])
        self.assertEqual(r.decode(result['packet']), data)

    def test_controls(self):
        for data in (b'', b'x', bytes(range(256)), random.Random(1).randbytes(4096)):
            result = r.search(data)
            self.assertLessEqual(result['bytes'], result['base'])
            self.assertEqual(r.decode(result['packet']), data)
        self.assertEqual(r.search(b'')['program'], ())

    def test_tie(self):
        self.assertEqual(r.pick([b'abc', b'def']), b'abc')

    def test_layout_and_layers(self):
        for n in (0, 1, 31, 256, 4097):
            data = random.Random(n).randbytes(n)
            for program in [(((13, 0),),), (((3, -1), (17, 2)), ((37, 0),))]:
                self.assertEqual(r.decode(r.encode(data, program)), data)

    def test_second_seed(self):
        x = bytearray(random.Random(301).randbytes(93))
        for i in range(93, 9000):
            x.append((x[i-11] + x[i-93]) % 256)
        result = r.search(bytes(x))
        self.assertEqual(result['program'][0], ((11, 1), (93, 1)))
        self.assertEqual(r.decode(result['packet']), x)

    def test_unseen_layouts(self):
        for width in (7, 19, 41, 89, 137, 223):
            rng = random.Random(123+width)
            data = bytearray(rng.randbytes(256*width))
            for i in range(0, width, 2):
                data[i::width] = bytes([rng.randrange(256)])*256
            result = r.search(bytes(data))
            self.assertLess(result['bytes'], result['prediction'])
            step, coefficient = result['program'][-1][0]
            self.assertEqual((step % width, coefficient), (0, 0))
            self.assertEqual(r.decode(result['packet']), data)
