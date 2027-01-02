import subprocess
import tempfile
import unittest
from pathlib import Path

from . import selective as s


class SelectiveTests(unittest.TestCase):
    def test_unchanged_champion(self):
        self.assertEqual(s.render('single_keep'),s.baseline('single_keep'))
        with self.assertRaises(ValueError):
            s.render('other')
        for name in s.MENU[1:]:
            src,_ = s.render(name)
            self.assertLess(src.index('evidence[i]=0'),src.index('consult(prefix,file)'))
            self.assertLess(src.index('evidence[i]+='),src.index('active[i]+='))
            self.assertEqual(src.count('clockBits==65536'),int(name=='window'))

    def test_boundary(self):
        probe = s.HERE.parent/'suffix/probe.cpp'
        prefix = probe.read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            for name in s.MENU[1:]:
                src,trie = s.render(name)
                (path/'backoff.h').write_text(trie)
                (path/'adaptive_expert.h').write_text(src)
                code = """
int main(){
    Expert e{};
    unsigned short x[16]={4096};
    x[7]=1;
    // Positive/zero coordinates are retained. An exact tie is not a majority.
    for(unsigned bad=8;bad<=9;bad++){
        fnu=bad-7;
        x[6]=256*fnu;
        for(int i=0;i<16;i++){
            e.correction[0][i]=2;
            e.evidence[i]=i<bad?-1:(i==15?0:1);
        }
        e.state.v[0]=1;
        e.forecast(x);
        for(unsigned i=0;i<16;i++){
            assert(e.evidence[i]==0);
            assert(e.correction[0][i]==(i<bad&&FIRE?VALUE:2));
        }
        assert(e.state.v[0]==1);
        e.evidence[0]=-2;
        e.forecast(x);
        assert(e.evidence[0]==-2);
    }
    // A correct positive prediction contributes a positive score from
    // the old weight. A zero old weight contributes nothing.
    for(int i=0;i<16;i++){e.hidden[i]=1;e.evidence[i]=0;}
    e.active[0]=1;e.active[1]=0;e.finalP=.25f;
    e.learn(1);
    assert(e.evidence[0]==.75f && e.evidence[1]==0);
    assert(e.active[1]==.75f/256);
"""
                code = code.replace('FIRE','bad>8' if name in ('majority','window') else 'true')
                code = code.replace('VALUE','1' if name=='soft' else '0')
                if name == 'window':
                    code += """
    for(int i=0;i<16;i++){e.evidence[i]=-1;e.correction[0][i]=3;}
    e.clockBits=65535;
    e.forecast(x);
    assert(e.correction[0][1]==3);
    e.clockBits=65536;
    e.forecast(x);
    assert(e.correction[0][1]==0 && e.clockBits==0);
"""
                (path/'test.cpp').write_text(prefix+code+'}')
                subprocess.run(['g++','-O2','-ffp-contract=off','test.cpp','-o','test'],
                               cwd=path,check=True)
                subprocess.run(['./test'],cwd=path,check=True)

    def test_reject_price_and_evidence_changes(self):
        d = s.prior.read('selective')
        grid = d['grid']
        d['trace']['checks'][0][1]=65536
        with self.assertRaises(ValueError):
            s.check_diagnostics(grid,d['stats'],d['trace'])
        grid['harm']['repack']['rows'][0]['total']-=1
        with self.assertRaises(ValueError):
            s.validate(grid)

    def test_receipts(self):
        report = s.audit()
        self.assertLessEqual(report['best']['total'],569139)
        self.assertGreater(report['gate']['checks'],0)
