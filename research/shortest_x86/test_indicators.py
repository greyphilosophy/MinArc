import json
import subprocess
import tempfile
import unittest
import indicators as ind

class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ind.HERE/'indicators.json').read_text())

    def test_full_grid(self):
        m=ind.menus(self.d)
        self.assertEqual(len(m['portfolio']),35)
        self.assertEqual(len(m['stream']),32)
        self.assertEqual(m['stream'][0],497190)
        self.assertEqual(min(m['portfolio']),572820)
        self.assertEqual(self.d['sources'],ind.fingerprints())

    def test_omitted_overhead(self):
        self.d['dynamic'][3]['selector']=0
        with self.assertRaises(ValueError):
            ind.menus(self.d)

    def test_reordered(self):
        self.d['screen']['rows'].reverse()
        with self.assertRaises(ValueError):
            ind.menus(self.d)

    def test_replay_binding(self):
        self.d['reference']['inner']=self.d['dynamic'][0]['inner']
        with self.assertRaises(ValueError):
            ind.menus(self.d)

    def test_trace_binding(self):
        self.d['dynamic'][1]['stream']=''
        with self.assertRaises(ValueError):
            ind.menus(self.d)

    def test_states(self):
        src=r'''
#include "indicators.h"
#include <cassert>
int main(){
    for(unsigned m=0;m<32;m++){
        Indicators s{}, t{};
        for(unsigned j=0;j<10000;j++){
            unsigned p=(j*731)&4095, f=j/500;
            if(j%500==0)t=Indicators{};
            unsigned a=s.forecast(p,f,m), b=t.forecast(p,f,m);
            assert(a==b && a<4096 && (m||a==p));
            unsigned y=(j*71%503)<251;
            s.learn(y,m); t.learn(y,m);
            assert(s.variance>0 && s.wealth>0 && s.wealth<1);
        }
    }
    Indicators s{};
    for(unsigned j=0;j<32;j++){
        assert(s.forecast(1024,0,1)==1024);
        s.learn(j==31,1);
    }
    assert(s.forecast(1024,0,1)>1024);
    Indicators k{};
    k.forecast(1,0,16);
    k.learn(1,16);
    assert(k.wealth>.5f);
}
'''
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-O3','-I',ind.HERE,'-ffp-contract=off','-x','c++',
                            '-','-o','check'],input=src,text=True,cwd=d,check=True)
            subprocess.run(['./check'],cwd=d,check=True)

if __name__=='__main__':
    unittest.main()
