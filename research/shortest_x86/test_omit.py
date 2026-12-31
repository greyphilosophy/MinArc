import unittest
from omit import HERE,json,require

def audit(d):
    ref=json.loads((HERE/'fork.json').read_text())
    require(d['winner']==ref['linked'][3])
    require(d['cached']['size']==3141622 and d['cached']['sha']==ref['replay'][1]['sha'])
    require([x['mask'] for x in d['rows']]==[1,2,3])
    for x in d['rows']:
        require([x[k] for k in ('loader','side','geo','pic')]==[1102,4628,37781,18275])
        require(x['total']==61786+x['main']+x['packed']>=571670)
        require(f"price {x['packed']} {x['main']}" in (HERE/'Omit.lean').read_text())

class Audit(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((HERE/'omit.json').read_text())
    def test_checked(self):audit(self.d)
    def test_missing(self):
        self.d['rows'].pop()
        with self.assertRaises(ValueError):audit(self.d)
    def test_price(self):
        self.d['rows'][1]['packed']-=1
        with self.assertRaises(ValueError):audit(self.d)
    def test_wrong_output(self):
        self.d['cached']['sha']=''
        with self.assertRaises(ValueError):audit(self.d)
