import json
from decimal import Decimal, localcontext
import unittest

from .width import HERE, PLANS, SCALE, header, q24, render, validate


class TestWidth(unittest.TestCase):
    def test_log_ticks(self):
        with localcontext() as ctx:
            ctx.prec = 64
            for n in [1,2,3,7,32767,32768,32769,65535,65536]:
                exact = (Decimal(65536)/n).ln()/Decimal(2).ln()*SCALE
                self.assertLess(abs(Decimal(q24(n))-exact),1)
        with self.assertRaises(ValueError):
            q24(0)

    def test_dimensions(self):
        text='#define WIDTH 64\n'
        self.assertEqual(header(text,'68'),'#define WIDTH 68\n')
        with self.assertRaises(ValueError):
            header(text,'1000')

    def test_ledger(self):
        rows=json.loads((HERE/'width.json').read_text())
        for name,contents in render(rows).items():
            self.assertEqual((HERE/name).read_text(),contents)
        self.assertEqual([r['plan'] for r in rows],PLANS)
        rows[1]['main']+=1
        with self.assertRaises(ValueError):
            validate(rows)
        rows[1]['main']-=1
        rows[1]['files'][0]+=1
        with self.assertRaises(ValueError):
            validate(rows)
