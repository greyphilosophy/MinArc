import copy
import shutil
import unittest

from optimization import portfolio as p


class Portfolio(unittest.TestCase):
    def sample(self):
        rows = []
        for i,name in enumerate(p.NAMES+p.RECORDS):
            price = 1000-i
            builds = [dict(flags=flags,total=price+j,sha256=str(j))
                      for j,flags in enumerate(p.LAYOUTS)]
            rows.append(dict(name=name,total=price,payload=900,guidance=10,
                             reader=price-900,stream=890,builds=builds,
                             sha256='0',decode=dict(user=1,system=0)))
        return rows

    def test_residual(self):
        self.assertEqual(p.residual_flag(), '-DMAB_RESIDUAL_LAG=216')

    def test_reject(self):
        rows=self.sample()
        with self.assertRaises(ValueError):
            p.certificate(rows[:-1])
        for field,value in [('sha256','1'),('total',12),('builds',[])]:
            bad=copy.deepcopy(rows)
            bad[-1][field]=value
            with self.assertRaises(ValueError):
                p.certificate(bad)
        del rows[0]['decode']
        with self.assertRaises(ValueError):
            p.certificate(rows)

    @unittest.skipUnless(shutil.which('lean'),'requires Lean 4.19')
    def test_prices(self):
        p.check_lean(self.sample())
