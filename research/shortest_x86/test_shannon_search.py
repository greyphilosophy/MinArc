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


class Shared(unittest.TestCase):
    def test_joint_charge(self):
        from .shannon_shared import runs

        rows = [f"{i} {i} 0" for i in range(16384)]
        rows[2:4] = ["2 1 28", "3 1 18"]
        rows[5:7] = ["5 1 25", "6 2 25"]
        output = "\n".join(rows).encode()
        self.assertEqual(runs(output), [[2, 3, 1, 46]])
        self.assertEqual(runs(output, 46), [[2, 3, 1, 46]])
        self.assertEqual(runs(output, 47), [])

    def test_reader_forms(self):
        from .shannon_shared import shared

        for form in ("direct", "range", "switch"):
            _, lut = shared([2, 3, 1, 46], form)
            self.assertEqual(list(lut[:5]), [0, 1, 1, 1, 4])
            self.assertTrue((lut + lut[::-1] == 32767).all())
