import json
import unittest

import shtuka as s


class StateTests(unittest.TestCase):
    def test_suffix(self):
        for width in (10,16):
            mask = (1 << width)-1
            for x in range(mask+1):
                for bit in (0,1):
                    wide = (x | 0xff000000)
                    scaled = 2*x
                    updated = ((2*(scaled>>1)+bit)&mask)<<1
                    self.assertEqual(updated>>1, ((2*wide+bit)&0xffffffff)&mask)

    def test_rotations(self):
        for plan in s.PLANS:
            self.assertEqual(s.signature(plan),s.signature((0,0,0)))
            for i in range(24064):
                j = (i&~7)|((i+plan[2])&7)
                self.assertEqual((j&~7)|((j-plan[2])&7),i)
        with self.assertRaises(ValueError):
            s.signature((0,1,0))

    def test_layout(self):
        with self.assertRaises(ValueError):
            s.stride(bytes(1080))

    def test_ledger(self):
        for mutate in (lambda r:r['images']['leaves'].pop(),
                       lambda r:r['images']['leaves'][1].__setitem__(3,1),
                       lambda r:r['handoff']['files'].pop('book1'),
                       lambda r:r['screen']['states'][2].update(trace='bad')):
            report = json.loads((s.branch.HERE/'shtuka_results.json').read_text())
            s.audit(report)
            mutate(report)
            with self.assertRaises(ValueError):
                s.audit(report)
