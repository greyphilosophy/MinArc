import subprocess
import tempfile
import unittest
from pathlib import Path
from . import reuse as r


class WeightReuseTests(unittest.TestCase):
    def test_certified_grid(self):
        report = r.audit()
        self.assertLessEqual(report['best']['total'], 569117)
        self.assertGreater(report['selections'], 0)
        grid = r.prior.read('reuse')['grid']
        grid['wide_restore']['repack']['rows'][0]['total'] -= 1
        with self.assertRaises(ValueError):
            r.validate(grid)
        del grid['wide_restore']
        with self.assertRaises(ValueError):
            r.validate(grid)

    def test_control(self):
        self.assertEqual(r.render('base'), r.wide('base'))
        self.assertEqual(r.render('single_keep'), r.baseline('single_keep'))
        with self.assertRaises(ValueError):
            r.render('unknown')

    def test_native_decisions(self):
        probe = r.HERE.parent/'suffix/probe.cpp'
        prefix = probe.read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            for name in r.MENU[2:]:
                src, trie = r.render(name)
                (path/'adaptive_expert.h').write_text(src)
                (path/'backoff.h').write_text(trie)
                wide = name.startswith('wide_')
                code = """
int main(){
    Expert e{};
    unsigned short x[16]={4096};
    x[7]=1;
    e.forecast(x);
    assert(e.remaining==0);
    fnu=1;
    x[6]=256;
    e.fails=BANK;
    auto &live=e.correction[BANK];
    live[0]=live[1]=live[2]=2;
    e.forecast(x);
    assert(e.remaining==8192 && FROZEN[0]==2 && SCORE[0]==0);
    assert(e.active==live);
    live[0]=live[1]=live[2]=1;
    for(int i=0;i<16;i++)e.hidden[i]=0;
    e.hidden[0]=1;
    e.hidden[1]=-1;
    e.finalP=.5f;
    e.learn(1);
    assert(e.remaining==8191 && SCORE[0]==.5f && SCORE[1]==-.5f);
    assert(live[0]==1+1.f/512 && FROZEN[0]==2);
    e.remaining=1;
    e.hidden[0]=e.hidden[1]=0;
    e.learn(0);
    assert(e.remaining==0 && live[0]==TARGET);
    assert(live[1]==1-1.f/512 && live[2]==1);
    live[0]=3;
    e.learn(0);
    assert(live[0]==3);
    e.fails=BANK;
    e.forecast(x);
    assert(e.remaining==0);
    fnu=2;
    x[6]=512;
    e.forecast(x);
    assert(e.remaining==8192 && FROZEN[0]==3 && SCORE[0]==0);
}
"""
                code = code.replace('BANK', '5' if wide else '0')
                code = code.replace('FROZEN', 'e.frozen[5]' if wide else 'e.correction[1]')
                code = code.replace('SCORE', 'e.score[5]' if wide else 'e.correction[2]')
                code = code.replace('TARGET', '(3+1.f/512)/2' if name.endswith('blend') else '2')
                (path/'test.cpp').write_text(prefix+code)
                subprocess.run(['g++', '-O2', '-ffp-contract=off', 'test.cpp', '-o', 'test'],
                               cwd=path, check=True)
                subprocess.run(['./test'], cwd=path, check=True)
