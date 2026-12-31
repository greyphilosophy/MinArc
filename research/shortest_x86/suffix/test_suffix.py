"""Offline evidence checks plus direct tests of the generated C++ trie."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import audit, runner
from .models import ALL, generate


class SuffixTests(unittest.TestCase):
    def test_inputs(self):
        audit.evidence()
        self.assertEqual(len(ALL),51)
        with self.assertRaises(KeyError):
            generate('missing')
        for name in ALL:
            src,trie=generate(name)
            self.assertIn('ppm.learn(y)',src)
            self.assertNotIn('ppm.learn(y)',src.split('void learn')[0])
            self.assertEqual(trie.count('void distribute()'),1)

    def test_real_trie(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            for name in ('discount','epstein'):
                (path/'backoff.h').write_text(generate(name)[1])
                (path/'test.cpp').write_text(r"""
#include <cassert>
#include <cmath>
#define PPM_DEPTH 10
#define PPM_UPDATE 1
#include "backoff.h"
using namespace backoff;
int main(){
    Model model{};
    assert(model.forecast()==2048);
    for(unsigned i=0;i<1000;i++){
        unsigned value=i%9==0?255:0;
        for(int b=7;b>=0;--b){
            unsigned a=model.forecast();
            assert(a==model.forecast() && a<4096);
            model.learn((value>>b)&1);
        }
        assert(model.prefix==1 && model.used<=(i+1)*11);
        assert(model.live<=10);
    }
    model.distribute();
    for(int i=256;i<512;i++)assert(model.mass[i]>0);
    assert(std::isfinite(model.mass[1]) && model.mass[1]>0);
    for(U j=1;j<=model.used;j++)assert(trie[j].count>0);
}
""")
                subprocess.run(['g++','-O2','test.cpp','-o','test'],cwd=path,check=True)
                subprocess.run([path/'test'],cwd=path,check=True)

    def test_ledger(self):
        rows=audit.candidates()
        self.assertEqual(len({r['sha'] for r in rows}),len(rows))
        self.assertEqual(audit.certificate(rows),(audit.HERE/'Prices.lean').read_text())
        for field in ('geo','packed','main','total'):
            with self.assertRaises(ValueError):
                audit.price(dict(rows[0],**{field:rows[0][field]+1}))

    def test_native(self):
        winner=audit.verify()
        self.assertLess(winner['total'],570421)
        self.assertLess(winner['main'],496323)
        for field in ('sha','size','output','exact','native'):
            with self.assertRaises(ValueError):
                audit.verify_native(winner,dict(audit.read('native'),**{field:None}))

    def test_accounting(self):
        self.assertGreater(min(runner.ledger().values()),0)
