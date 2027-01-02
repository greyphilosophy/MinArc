import copy
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .audit import audit, check, select
from .model import HERE, PLANS, hidden


class ChampionTests(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(audit()['total'], min(
            row['total'] for row in json.loads((HERE/'grid.json').read_text())))

    def test_invalid(self):
        rows = json.loads((HERE/'grid.json').read_text())
        for key, value in [('plan', rows[2]['plan']), ('bss', 10),
                           ('coded', [1, 2]), ('total', rows[1]['total']-1)]:
            broken = copy.deepcopy(rows)
            broken[1][key] = value
            with self.assertRaises(ValueError):
                check(broken)
        with self.assertRaises(ValueError):
            check(rows[:-1])

    def test_incumbent(self):
        old = dict(total=20)
        for cost in (19, 20, 21):
            challenger = dict(total=cost)
            self.assertIs(select([old, challenger]), challenger if cost < 20 else old)

    def test_render(self):
        self.assertEqual(PLANS, list(itertools.product([3,5],[0,2],[16,19],[1,2])))
        for plan in PLANS:
            src, _ = hidden(plan)
            self.assertLess(src.index('matchRows[suggestion-256].v[i]+='),
                            src.index('passage.append(c)'))
            self.assertLess(src.index('passage.append(c)'), src.index('x+=matchRows'))
        with self.assertRaises(ValueError):
            hidden((0,0,0,0))

    def test_implementation(self):
        # Two equal contexts, different predecessors. Longest wins.
        code = r"""
#include <cassert>
#include "match.h"
static Passage<3,0,16,2> passage;
#include "head.h"
int main(){
    static Passage<3,2,16,2> gate;
    for(unsigned char c: "123abcX!456abcY!123abc"){
        if(!c)break;
        gate.append(c);
    }
    assert(gate.suggestion()==256+'X');
    gate.append('X');
    assert(gate.suggestion()==256+'!');
    gate.append('Z');
    assert(!gate.suggestion());
    static Passage<3,2,16,1> overlap;
    for(unsigned i=0;i<5;i++)overlap.append(0);
    assert(overlap.suggestion()==0);
    overlap.append(0);
    assert(overlap.suggestion()==256);
    static Passage<3,0,16,2> tied;
    for(unsigned char c: "1abcX2abcY3abc")if(c)tied.append(c);
    assert(tied.suggestion()==256+'Y');
    unsigned x=17;
    for(unsigned i=0;i<2048;i++){
        x=1664525*x+1013904223;
        unsigned byte=i%7?i%13:x>>24;
        for(int k=7;k>=0;k--){
            unsigned prefix=correctionHead.prefix;
            unsigned p=correctionHead.predict(x&32767);
            assert(p<32768);
            if(!passage.live || !prefix && !passage.suggestion())
                assert(p==(x&32767));
            correctionHead.learn((byte>>k)&1);
        }
        assert(passage.n==i+1 && passage.text[i]==byte);
        if(passage.live){
            assert(passage.live<passage.n && passage.span<=passage.live);
            for(unsigned j=1;j<=passage.span;j++)
                assert(passage.text[passage.n-j]==passage.text[passage.live-j]);
        }
    }
}
"""
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp)/'check'
            subprocess.run(['g++','-std=c++17','-I',HERE,'-x','c++','-','-o',exe],
                           input=code, text=True, check=True)
            subprocess.run([exe], check=True)
