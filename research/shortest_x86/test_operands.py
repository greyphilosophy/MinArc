import json
import unittest
from operands import HERE,require

def audit(d):
    fork=json.loads((HERE/'fork.json').read_text())
    require(d['winner']==fork['linked'][3] and d['replay']==fork['replay'][1])
    require([r['mask'] for r in d['rows']]==[2,8,1,4,16,31])
    for r in d['rows']:
        require([k for n,k in r['screen']]==([0] if r['mask']==2 else [3,6]))
        require(min(r['screen'])==[r['main'],r['shift']])
        require([r[k] for k in ('loader','side','geo','pic')]==[1102,4628,37781,18275])
        require(r['total']==61786+r['packed']+r['main']>=d['winner']['total'])
        require(f"price {r['packed']} {r['main']}" in (HERE/'Operands.lean').read_text())

class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((HERE/'operands.json').read_text())
    def test_prices(self):
        audit(self.d)
    def test_missing(self):
        self.d['rows'].pop()
        with self.assertRaises(ValueError):audit(self.d)
    def test_cost(self):
        self.d['rows'][0]['packed']-=1
        with self.assertRaises(ValueError):audit(self.d)
