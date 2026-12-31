import json
from pathlib import Path
import unittest
import unified as app
from optimization.semantic import Classes,Cost,expand
import equivalence as eq


class Semantic(unittest.TestCase):
    def test_classes(self):
        group=Classes()
        a,b=Cost(6,1,0,0),Cost(3,2,8,2)
        for v in [a,b,Cost(4,3,8,2),b]:group.offer('inner',v,'same')
        group.offer('other',Cost(1,1,0,0),'different')
        self.assertEqual(group.representatives('inner'),[(b,'same'),(a,'same')])
        self.assertEqual(list(expand([range(2),range(2)])),[(0,0),(0,1),(1,0),(1,1)])

    def test_rename(self):
        layouts=list(eq.layouts())
        self.assertEqual(len({tuple(x) for x in layouts}),90)
        self.assertTrue(all(sorted(x)==list(range(10)) and x[9]!=5 for x in layouts))
        with self.assertRaises(ValueError):eq.rename('',[0]*10)
        bad=list(range(10))
        bad[5],bad[9]=bad[9],bad[5]
        with self.assertRaises(ValueError):eq.rename('',bad)

    def test_chains(self):
        src=(app.HERE/'unified.S').read_text()
        syms=dict(outbuf=256,masks=0,cells=819200,weights=0,digits_end=2048,packet=2048)
        sites=eq.choices(src,syms)
        self.assertEqual(len(sites),5)
        self.assertEqual(eq.realize(src,sites,[0]*5),src)
        alt=eq.realize(src,sites,[1]*5)
        self.assertIn('lea r15d,[rsi+125]',alt)
        self.assertIn('push rdx\n    push offset name',alt)
        self.assertNotIn('mov edi,offset outbuf',alt)
        self.assertEqual(len(eq.choices(src.replace('jnz .send','jz .send'),syms)),4)
        with self.assertRaises(ValueError):eq.choices(src,dict(syms,outbuf=257))

    def test_receipt(self):
        path=app.HERE/'round17.json'
        a=json.loads(path.read_text())
        best=app.front_check(a)
        self.assertEqual(best['cost']['stored'],min(min(g['prices']) for g in a['frontier']['regions']))
        a['frontier']['regions'][0]['prices'].pop()
        with self.assertRaises(ValueError):app.front_check(a)

    def test_wrong_contract(self):
        a=json.loads((app.HERE/'round17.json').read_text())
        a['finalists'][0]['inner']=''
        with self.assertRaises(ValueError):app.front_check(a)
