import json
import unittest
from pathlib import Path
from . import converge as cv


def row(p,n):
    return dict(plan=list(p),stream=1,sizes=[n+3,n,n+1])


class Tests(unittest.TestCase):
    def test_plateau(self):
        # Equal sizes must never move the center or skip remaining probes.
        rows=[row((14,4,9,17),100)]
        hist=cv.search(None,rows,lambda _,p:row(p,100),2)
        self.assertEqual([h[1] for h in hist],[2,1,1,1])
        self.assertEqual([h[-1] for h in hist],[0]*4)
        self.assertTrue(set(cv.PROBES)<=set(tuple(r['plan']) for r in rows))

    def test_last_probe_reopens(self):
        rows=[row((14,4,9,17),100)]
        hist=cv.search(None,rows,lambda _,p:row(p,90 if p==cv.PROBES[-1] else 110),1)
        self.assertEqual([h[1] for h in hist],[2,1,1,1,2,1])
        self.assertEqual(tuple(rows[hist[-1][-1]]['plan']),cv.PROBES[-1])
        self.assertTrue(all(cv.valid(tuple(r['plan'])) for r in rows))
        self.assertTrue(all(cv.valid(p) for p in cv.poll((64,16,16,29),8)))
        self.assertTrue(all(cv.valid(p) for p in cv.poll((2,1,0,1),1)))

    def test_book1(self):
        path=Path(__file__).with_name('converge-book1.json')
        report=json.loads(path.read_text())
        rows=report['rows']
        seed=json.loads(path.with_name('trust-book1.json').read_text())
        self.assertEqual(report['input_sha256'],seed['input_sha256'])
        self.assertEqual(rows[:report['seed']],seed['rows'])
        lookup={tuple(r['plan']):r for r in rows}
        rebuilt=list(seed['rows'])
        history=cv.search(None,rebuilt,lambda _,p:lookup[p],1)
        self.assertEqual(rebuilt,rows)
        self.assertEqual(history,report['history'])
        idx=report['selected']
        self.assertEqual(idx,min(range(len(rows)),key=lambda j:cv.tr.price(rows[j])))
        self.assertEqual(report['verified'],[j for i,_,_,j in history if i!=j] or [idx])
        self.assertIn(idx,report['verified'])
        self.assertEqual(history[-1][:2],[idx,1])
        for p in cv.poll(tuple(rows[idx]['plan']),1):
            self.assertLessEqual(cv.tr.price(rows[idx]),cv.tr.price(lookup[p]))
        cv.tr.ph.d.lean(cv.proof(rows,history))
