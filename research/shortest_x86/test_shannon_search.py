import unittest

from .shannon_search import proposals, render


class Discovery(unittest.TestCase):
    def test_thresholds(self):
        rows = [f"{i} {i} 0" for i in range(16384)]
        rows[2] = "2 1 28"
        rows[3] = "3 1 18"
        choices = proposals("\n".join(rows).encode())
        self.assertEqual(choices[32], [])
        self.assertEqual(choices[24], [(2, 1)])
        self.assertEqual(choices[16], [(2, 1), (3, 1)])
        self.assertEqual(choices[8], choices[16])

    def test_fold(self):
        _, a = render([(0, 1), (13384, 17918)])
        self.assertEqual(a[13384], 17918)
        self.assertEqual(a[32767], 32766)
        self.assertTrue((a + a[::-1] == 32767).all())

    def test_reject_short_output(self):
        with self.assertRaises(ValueError):
            proposals(b"0 1 4\n")
