import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import parsons as p


class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((p.HERE/'parsons.json').read_text())

    def test_accounting(self):
        self.assertEqual(p.validate(self.d),0)
        self.assertEqual(self.d['audit']['sizes'],[444324,7467,40443,37361,17944])
        self.assertEqual(self.d['audit']['geo_to_obj1'],4928)
        self.assertEqual(self.d['audit']['price'],561481)
        self.assertEqual(self.d['builds'][0]['standalone'],573115)
        self.assertEqual(self.d['builds'][0]['compiler']['total'],580253)
        self.assertEqual(self.d['screen']['rows'][12]['main'],497106)

    def test_missing_mask(self):
        self.d['screen']['rows'].pop(9)
        with self.assertRaises(ValueError):
            p.validate(self.d)

    def test_wrong_contract(self):
        self.d['builds'][1]['proof']['certificate']['action']='carry'
        with self.assertRaises(ValueError):
            p.validate(self.d)

    def test_omitted_file_overhead(self):
        self.d['builds'][0]['compiler']['overhead']=0
        with self.assertRaises(ValueError):
            p.validate(self.d)

    def test_tampered_trace(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            path=root/'predictions'
            path.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'trace'):
                p.screen(root/'work',path,b'')

    def test_causal_decode(self):
        # Decoder learns from its own emitted bits. No encoder probability
        # table, state copy or source labels are supplied to its learner.
        src=r'''
#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "parsons.h"
template<unsigned M> bool check() {
    static Parsons<M> a{},b{};
    Coder ac;
    unsigned seed=811;
    unsigned char bits[8192],side[4]={};
    for(unsigned i=0;i<8192;i++) {
        unsigned p=a.forecast(i*103%4096,i/1024);
        if(p>4095||(!M&&p!=i*103%4096))return false;
        seed=1664525*seed+1013904223;
        unsigned y=bits[i]=seed>>31;
        ac.add(p,y);
        a.learn(y);
    }
    ac.finish("payload");
    Reader rd;
    rd.init("payload",side);
    for(unsigned i=0;i<8192;i++) {
        unsigned y=rd.read(b.forecast(i*103%4096,i/1024));
        b.learn(y);
        if(y!=bits[i])return false;
    }
    return true;
}
int main(){return !(check<0>()&&check<3>()&&check<12>()&&check<31>());}
'''
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(['g++','-std=c++17','-ffp-contract=off','-I',p.HERE,
                            '-x','c++','-','-o','test'],input=src,text=True,cwd=td,check=True)
            subprocess.run(['./test'],cwd=td,check=True)

if __name__=='__main__':
    unittest.main()
