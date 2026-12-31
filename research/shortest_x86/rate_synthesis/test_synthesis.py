import itertools,unittest
from palette import solve_palette
from synth import solve,model
from fit import generate
class Test(unittest.TestCase):
    def test_clamp(self):
        for h in (1,11,20,256):
            for g in [0,h,-h,h*17,-h*17]+list(range(-50,51)):
                self.assertEqual(solve(g,h),min(range(17),key=lambda q:g*(q-8)+h*(q-8)**2))
    def test_ties(self):
        for xs in ((-30,-5,70),(1,1,1),(-1,0,1),(0,0,0)):
            p=solve_palette(xs,1)
            best=min(sum(g*(q-8)+(q-8)**2 for g,q in zip(xs,qs))
                     for qs in itertools.product(range(17),repeat=3) if len(set(qs))<=2)
            self.assertEqual(p['cost'],1024*best)
            self.assertLessEqual(len(set(p['q'])),2)
    def test_prune(self):
        plan=next(p for p in generate() if p['name']=='prune')
        n=16-plan['row']['q'].count(0)
        s,d=model(plan)
        self.assertIn('#define LAYERS '+str(n)+'\n',d)
        self.assertEqual(len(s.split('U idx[]={')[1].split('};')[0].split(',')),n)
    def test_effect(self):
        p=solve_palette([-10,0,10],1)
        self.assertEqual(len(p['q']),3)
        self.assertEqual(p['q'],sorted(p['q'],reverse=True))
if __name__=='__main__':unittest.main()
