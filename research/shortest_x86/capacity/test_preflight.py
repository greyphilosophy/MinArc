import tempfile
import unittest
from pathlib import Path

from .bench import execution_order
from .models import PLANS
from .preflight import byte_bounds, modular_rank, diagnostics, rank, report, schedule


class PreflightTests(unittest.TestCase):
    def test_rank(self):
        self.assertEqual(modular_rank([[65521]]),0)
        self.assertEqual(byte_bounds(b"abab")["hankel_minor"],[2,2])
        self.assertEqual(rank([[0,1],[0,2]]),1)
        self.assertEqual(rank([[10**20,1],[10**20+1,1]]),2)
        self.assertEqual(set(diagnostics(b'a').values()),{0})
        self.assertEqual(diagnostics(bytes(range(17))),dict(
            hankel_minor_rank=16, affine_output_rank=15, state_bits=4, scalar_hinges=14))

    def test_order(self):
        with self.assertRaises(ValueError):
            schedule(b'')
        with self.assertRaises(ValueError):
            execution_order(['wide']*len(PLANS))
        for data in (b'a', b'abc '*100, bytes(range(256))*32):
            order,scores = schedule(data)
            self.assertEqual(schedule(data),(order,scores))
            actual = execution_order(order)
            self.assertCountEqual(actual,PLANS.keys())
            self.assertCountEqual(actual[-2:],['lower','upper'])

    def test_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bib'
            path.write_bytes(b'wrong')
            self.assertNotIn('historical_contest_bytes', report(path))
            with self.assertRaises(ValueError):
                report(path.parent)


class DeploymentTests(unittest.TestCase):
    def test_online_and_snapshot(self):
        from .architecture import pretraining, CALGARY, INCUMBENT
        result = pretraining(PLANS, CALGARY, {'contest':511909})
        self.assertEqual(result['online'], list(PLANS))
        self.assertEqual(result['conditional_contest']['contest']['excluded'],119)
        screen = result['local']
        self.assertEqual(len(screen['excluded']),117)
        self.assertEqual(len(screen['eligible']),27)
        self.assertEqual(screen['target'],INCUMBENT)
        self.assertFalse(any(x['state_bits'] for x in screen['eligible']))
        with self.assertRaises(ValueError):
            pretraining(PLANS,'0'*64,{})

    def test_ties_and_fractional_bytes(self):
        from .architecture import screen, floor_bytes
        self.assertEqual(floor_bytes(1,1,0,1),61369+3585)
        target = floor_bytes(32,32,1,0)
        for limit, bucket in [(target,'eligible'),(target-1,'excluded')]:
            self.assertTrue(any(row['name']=='base' and row['state_bits']==1
                                and not row['word_bits'] for row in screen(PLANS,limit)[bucket]))
        with self.assertRaises(ValueError):
            floor_bytes(32,32,-1,0)


class AcquisitionTests(unittest.TestCase):
    def test_support(self):
        from .acquisition import threshold
        # Exhaust every possible saving on a tiny histogram including ties.
        rows = [(2,9,2),(1,5,1),(1,3,3)]
        for budget in range(28):
            r = threshold(rows,budget)
            possible = [26,19,12,8,8]
            k = next((j for j,n in enumerate(possible) if n<=budget),5)
            self.assertEqual(r['changes'],k)
            if k:
                self.assertLess(budget+(k-1)*r['slope']+r['excess'],26)

    def test_archive(self):
        from .acquisition import analyze, record, change_limit, UNIT, FIXED
        from .audit import snapshot
        self.assertIsNone(change_limit(UNIT,0,FIXED+1))
        self.assertEqual(change_limit(3*UNIT,0,FIXED+1),0)
        info = analyze(snapshot(),record())
        self.assertEqual([r['max_changes_excluded'] for r in info['conditional_on_archive']],
                         [80,12,22,186,80,132,220,47,None])
        self.assertEqual([r['changes'] for r in info['reference']['comparisons']],
                         [0,5306,197,64773,68743])


class VelocityTests(unittest.TestCase):
    def test_rates(self):
        from .velocity import gains, ramp, charge
        ceilings = gains()
        self.assertEqual(charge(32767),369)
        self.assertEqual(ceilings[1],26590273)
        self.assertEqual(ramp(ceilings,0,2),[0,0,0])
        self.assertEqual(ramp(ceilings,1,2),[0,ceilings[1],ceilings[16]])
        self.assertEqual(ramp(ceilings,65536,1),[0,ceilings[32767]])
        with self.assertRaises(ValueError):
            ramp(ceilings,-1,1)

    def test_scope_and_latency(self):
        from .velocity import report, PREFIX
        from .audit import snapshot
        r = report(snapshot())
        self.assertEqual([len(x) for x in r['excluded_last_64'].values()],[8,7,6,5])
        self.assertEqual([row['name'] for row in r['plans']],list(PLANS))
        for row in r['plans']:
            sample = row['prefix']
            self.assertEqual(sample['first'],2)
            self.assertTrue(0 < sample['changed'] < PREFIX)
            self.assertTrue(sample['peak'] <= sample['total'] <= sample['peak']*sample['changed'])
            self.assertEqual(row['earliest_growth_after'],65536 if row['name']=='grow' else None)
            if row['name']=='upper':
                self.assertFalse(row['excluded_ramp_rates'])
