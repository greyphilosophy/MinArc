import unittest
from .model import render
from ..width_tiers.depth import generate


class TestInheritance(unittest.TestCase):
    def test_legacy(self):
        self.assertEqual(render('keep'), generate('d32_fixed'))

    def test_components(self):
        for name in ('state', 'correction', 'both'):
            src, _ = render(name)
            self.assertEqual(src.count('if(previousFile!=file)'), 1)
            self.assertEqual('state=Vector{};' in src, name != 'correction')
            self.assertEqual('for(auto &row:correction)' in src, name != 'state')
            self.assertLess(src.index('previousFile=file'), src.index('consult(prefix,file)'))

    def test_compiled_boundary(self):
        from pathlib import Path
        import subprocess
        import tempfile
        from .model import MENU
        probe = Path(__file__).resolve().parents[1]/'suffix/probe.cpp'
        prefix = probe.read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            for name in MENU:
                src, trie = render(name)
                (path/'backoff.h').write_text(trie)
                (path/'adaptive_expert.h').write_text(src)
                (path/'test.cpp').write_text(prefix + """
int main(int argc, char **argv) {
    Expert e{};
    unsigned short x[16]={4096};
    x[7]=1;
    for(unsigned file: {0u,1u,1u,2u}) {
        e.state.v[0]=1;
        e.correction[0][0]=1;
        e.weights[0][0]=1;
        x[6]=256*file;
        bool boundary=fnu!=file;
        fnu=file;
        e.forecast(x);
        assert(e.state.v[0]==!(boundary && atoi(argv[1])));
        assert(e.correction[0][0]==!(boundary && atoi(argv[2])));
        assert(e.weights[0][0]==1);
    }
}
""")
                subprocess.run(['g++','-include','initializer_list','test.cpp','-o','test'],
                               cwd=path, check=True)
                p = name.removeprefix('single_')
                subprocess.run(['./test', str(int(p in ('state','both'))),
                                str(int(p in ('correction','both')))], cwd=path, check=True)

    def test_prices(self):
        from .audit import choose
        old = dict(name='keep', total=100)
        for price in (99,100,101):
            new = dict(name='both', total=price)
            self.assertEqual(choose([new, old]), new if price < 100 else old)

    def test_receipts(self):
        from .audit import verify, validate, read
        verify()
        grid = read('grid')
        grid['both']['repack']['rows'][1]['total'] -= 1
        with self.assertRaises(ValueError):
            validate(grid, read('loss'))
