import subprocess
import tempfile
import unittest
from pathlib import Path
from . import audit
from .model import generate
from ..suffix.screen import HERE


class WidthTests(unittest.TestCase):
    def test_ledger(self):
        self.assertEqual(audit.verify()['total'],min(x['total'] for x in audit.candidates(audit.read('grid'))))
        self.assertTrue(all(x>0 for x in audit.ledger().values()))

    def test_bad_grid(self):
        for field,value in [('key',0),('total',1),('columns',False)]:
            grid = audit.read('grid')
            grid['w96_tiers']['repack']['rows'][1][field] = value
            with self.assertRaises((AssertionError, ValueError, RuntimeError)):
                audit.candidates(grid)

    def test_generated_ranks(self):
        # Feed the actual decoder's lexical update. Check every rank after
        # growth, a repeat, FIFO eviction and alternate eviction.
        src,trie = generate('w32_tiers')
        harness = (HERE/'probe.cpp').read_text().split('int main(')[0]+r"""
int main(){
    static Expert e{};
    auto word=[](unsigned n){
        for(int i=0;i<3;i++){e.observeWord('a'+n%26); n/=26;}
        e.observeWord(' ');
    };
    for(unsigned j=0;j<VOCAB;j++)word(j);
    for(unsigned j=1;j<=VOCAB;j++)assert(e.rank[j]==VOCAB-j);
    word(0);
    assert(e.rank[1]==0 && e.rank[2]==4095);
    word(VOCAB);
    assert(e.rank[1]==0 && e.vocab[1].uses==1);
    e.probWord[2]=0.5f;
    word(VOCAB+1);
    assert(e.rank[2050]==0 && e.rank[1]==1);
    bool seen[VOCAB]={};
    for(unsigned j=1;j<=VOCAB;j++){
        auto k=e.rank[j];
        assert(k<VOCAB && !seen[k]);
        seen[k]=true;
        assert(e.ageOf(j)/1024==unsigned((k>=128)+(k>=1152)));
    }
    assert(e.ageOf(0)==0);
}
"""
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            (w/'check.cpp').write_text(harness)
            subprocess.run(['g++','-O2','check.cpp','-o','check'],cwd=w,check=True)
            subprocess.run([w/'check'],cwd=w,check=True)

    def test_ungated_recall(self):
        from . import recall
        from ..association.models import generate as association
        src, trie = association('recall+clocks')
        self.assertEqual(generate(recall.NAME),
                         (src.replace('#define WIDTH 32', '#define WIDTH 64'), trie))
        self.assertNotIn('float keep=', src)
        self.assertIn('#define NEIGHBORS 512', src)
        self.assertIn('.5f*i/WIDTH', src)

    def test_extended_prices(self):
        from . import recall
        cells = recall.grid()
        rows = recall.candidates(cells)
        self.assertEqual(len(rows), 36)
        self.assertEqual(recall.verify()['total'], min(x['total'] for x in rows))
        cells[recall.NAME]['repack']['sources'][0] = 'stale'
        with self.assertRaises((AssertionError, ValueError, RuntimeError)):
            recall.candidates(cells)

    def test_depth_cross(self):
        from . import depth
        for name, (size, schedule) in depth.MENU.items():
            src, trie = depth.generate(name)
            base, expected = generate('w64_recall_clocks')
            base = base.replace('#define NEIGHBORS 512', f'#define NEIGHBORS {size}')
            if schedule == 'fixed':
                base = base.replace('(.5f+.5f*i/WIDTH)*state.v[i]', '.75f*state.v[i]')
            self.assertEqual((src, trie), (base, expected))

    def test_depth_receipts(self):
        from . import depth
        cells = depth.grid()
        rows = depth.candidates(cells)
        self.assertEqual(len(rows), 68)
        self.assertEqual(list(cells)[12:], [f'd{d}_fixed' for d in (24, 36, 40, 48, 56)])
        self.assertEqual(set(depth.ledger()['reused']), set(depth.ORIGINAL))
        self.assertEqual(depth.verify()['total'], min(x['total'] for x in rows))
        for n in depth.MENU:
            shortened = dict(cells)
            del shortened[n]
            with self.assertRaises((AssertionError, ValueError, RuntimeError)):
                depth.candidates(shortened)
        cells['d8_fixed']['repack']['rows'][1]['total'] += 1
        with self.assertRaises((AssertionError, ValueError, RuntimeError)):
            depth.candidates(cells)
