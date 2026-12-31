import itertools, json, unittest
from collections import Counter
import reach_certificate as rc
from reachability import HERE, PAIRS, frontier, source


class TestReachability(unittest.TestCase):
    def setUp(self):
        self.a=json.loads((HERE/'round16.json').read_text())

    def test_small(self):
        for r in self.a['regions']:
            sites=r['sites'][:10]+[[2,6]]
            exact=Counter(r['fixed']+sum(p) for p in itertools.product(*sites))
            got=frontier(r['fixed'],sites)
            self.assertEqual(dict(got['prices']),exact)
            self.assertEqual(got['lower'],min(exact))

    def test_missing(self):
        rc.audit(self.a)
        self.a['regions'].pop()
        with self.assertRaises(ValueError):rc.audit(self.a)

    def test_mutation(self):
        self.a['regions'][2]['sites'][0][0]+=1
        with self.assertRaises(ValueError):rc.audit(self.a)

    def test_inner(self):
        self.a['regions'][0]['neighbors'][2]['inner']='unknown'
        with self.assertRaises(ValueError):rc.audit(self.a)

    def test_unresolved(self):
        self.a['outside']='closed'
        with self.assertRaises(ValueError):rc.audit(self.a)

    def test_templates(self):
        for i in range(3):
            for b in range(2):
                src=source(i,[b]*len(PAIRS))
                self.assertNotIn('@@',src)
                self.assertEqual(src.count('jumpStart:'),1)
