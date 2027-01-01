import copy
import json
import subprocess
import unittest
from . import rates as sweep


class ExtendedRates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((sweep.HERE/'rates.json').read_text())
        cls.grid=sweep.plans()

    def test_gain_grid(self):
        self.assertEqual({tuple(g) for band in self.grid for g,_ in band},
                         {(a,b,c) for a in (8,10,12) for b in (10,12,14) for c in range(6,13)})

    def test_missing_band(self):
        data=copy.deepcopy(self.data)
        data['bands'].pop()
        with self.assertRaises(ValueError):
            sweep.validate(data,self.grid)

    def test_wrong_rate(self):
        data=copy.deepcopy(self.data)
        data['bands'][0]['rows'][0]['gains'][2]=5
        with self.assertRaises(ValueError):
            sweep.validate(data,self.grid)

    def test_short_cut(self):
        data=copy.deepcopy(self.data)
        cut=next(x for band in data['bands'] for row in band['rows']
                 for x in row['layouts'] if x['cut'])
        cut['lower']-=1
        with self.assertRaises(ValueError):
            sweep.validate(data,self.grid)

    def test_open_price(self):
        rows,winner,_,_=sweep.validate(self.data,self.grid)
        rows=copy.deepcopy(rows)
        rows[9,8]['layouts'][7]['lower']=0
        with self.assertRaises(subprocess.CalledProcessError) as ctx:
            sweep.s.lean(sweep.certificate(rows,winner,self.data['bands']))
        self.assertIn('is false',ctx.exception.stdout)
