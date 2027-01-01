import unittest
from . import transitions as t


class Transitions(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(t.schedule('reset'), {5:'zero',8:'zero',9:'zero',10:'zero',11:'zero'})
        self.assertEqual(t.schedule('restore')[8], 'restore')
        self.assertEqual(t.schedule('mixed')[5], 'half')
        self.assertEqual(t.schedule('mixed')[8], 'zero')

    def test_selection(self):
        old = dict(total=100)
        for cost in (99,100,101):
            new = dict(total=cost)
            self.assertIs(t.choose([old,new]), new if cost < 100 else old)

    def test_evidence(self):
        t.audit()
        grid = t.prior.read('transitions')
        grid['restore']['repack']['rows'][0]['packed'] += 1
        with self.assertRaises(ValueError):
            t.validate(grid)

    def test_compiled_schedule(self):
        import subprocess
        import tempfile
        prefix = (t.HERE.parent/'suffix/probe.cpp').read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as td:
            path = t.Path(td)
            for name in t.MENU:
                code, trie = t.render(name)
                (path/'adaptive_expert.h').write_text(code)
                (path/'backoff.h').write_text(trie)
                lines = [prefix, 'int main(){Expert e{}; unsigned short x[16]={4096}; x[7]=1;']
                for i in range(12):
                    action = t.schedule(name).get(i)
                    value = 2*(i+1)
                    expected = {'zero':0,'half':value//2,'joint':value//2,
                                'restore':value-2, None:value}[action]
                    corr = 1 if action == 'joint' else 2
                    lines.append(f"""
                        fnu={i}; x[6]=256*fnu;
                        e.state.v[0]={value}; e.correction[0][0]=2;
                        e.forecast(x);
                        assert(e.state.v[0]=={expected} && e.correction[0][0]=={corr});
                        e.state.v[0]=53; e.correction[0][0]=3;
                        e.forecast(x);
                        assert(e.state.v[0]==53 && e.correction[0][0]==3);
                    """)
                (path/'test.cpp').write_text('\n'.join(lines)+'}')
                subprocess.run(['g++','test.cpp','-o','test'],cwd=path,check=True)
                subprocess.run(['./test'],cwd=path,check=True)
