"""No Calgary inputs or stored native binaries are needed for these checks."""
from copy import deepcopy
from pathlib import Path
import random
import subprocess as sp
import tempfile
import unittest

from zipfile import ZipFile
from .build import checkpoint,reader_source
from .certificate import witness
from .choose import audit,read
from .plan import SRC, LAWS, MASKS, rule
from .runner import EVIDENCE as E, summarize


class Arithmetic(unittest.TestCase):
    def test_word_products(self):
        rng=random.Random(20261230)
        for bits in (12,15):
            d=2<<bits
            for p in [0,1,d//4-1,d//4,d//2-2,d//2-1,*[rng.randrange(d//2) for _ in range(50)]]:
                w=2*p+1
                for span in (1,d-1,d,d+1,2**32-1,rng.randrange(1,2**32)):
                    hi,lo=divmod(span,d)
                    self.assertLess(lo*w,2**32)
                    self.assertLess(hi*w,2**32)
                    self.assertLess(span*w,2**64)
                    self.assertEqual(hi*w+lo*w//d,span*w//d)
                    self.assertLess(span*w//d,span)
        template='packet+539642; q+b*(z-q>>13)+(b*(z-q&0x1fff)>>13)'
        changed=reader_source(template,497026,15,True)
        self.assertIn('>>16',changed)
        self.assertIn('packet+539607',changed)

    def test_checkpoint_rejected_before_build(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'checkpoint.zip'
            for n in (1,23968):
                with ZipFile(path,'w') as z:
                    z.writestr('runs/key5/decoder.cpp',bytes(n))
                with self.assertRaises(ValueError):
                    checkpoint(path)

    def test_limits(self):
        self.assertEqual(len(MASKS),69)
        for f in MASKS:
            used={15872+((h&f)<<5)+low for h in range(256) for low in range(32)}
            self.assertEqual(len(used),512)
            self.assertGreaterEqual(min(used),15872)
            self.assertLess(max(used),24064)

    def test_all_quantization_bins(self):
        # Cross-check the actual host function against all six emitted reader
        # fragments at every bin boundary, midpoint and the saturation point.
        cpp=(SRC/'bench.cpp').read_text()
        code=['using U=unsigned;',cpp[cpp.index('struct Law'):cpp.index('static constexpr int K=')].replace(
            'LAWS_HERE',','.join('{%d,%d,%d}'%x for x in LAWS)),
            cpp[cpp.index('static unsigned quantize'):cpp.index('int main()')]]
        for i,law in enumerate(LAWS):
            code.append(f'U reader{i}(float prob){{'+rule(law)+'}')
        code.append('int main(){for(U j=0;j<=65536;j++){float p=j/65536.f;')
        for i,law in enumerate(LAWS):
            code.append(f'if(reader{i}(p)!=(quantize(p,laws[{i}])) || reader{i}(p)>={1<<law[0]})return {i+1};')
        code.append('}}')
        with tempfile.TemporaryDirectory() as d:
            sp.run(['g++','-x','c++','-std=c++17','-O2','-o','test','-'],cwd=d,
                   input='\n'.join(code),text=True,check=True)
            sp.run(['./test'],cwd=d,check=True)


class Evidence(unittest.TestCase):
    def test_grid(self):
        data=read(E/'search.json')
        best=audit(data)
        self.assertEqual((best['id'],best['total'],best['main'],best['packed']),
                         (128,572771,497026,12901))
        self.assertEqual(len({r['sha'] for r in data['rows']}),140)
        self.assertEqual(len({r['stream'] for r in data['rows']}),114)
        self.assertEqual(data['rows'],sum([read(E/(k+'.json'))['rows']
                                           for k in ['pack1','pack2','wide']],[]))
        self.assertEqual(witness(data,read(E/'weights.json')),(E/'Minimum.lean').read_text())
        self.assertEqual(data['spectrum'],read(E/'spectrum.json')['rows'])
        self.assertEqual(data['keys'],read(E/'first.json')['keys']+read(E/'second.json')['keys'])
        self.assertEqual(best,read(E/'rebuild.json')['row'])

    def test_invalid(self):
        data=read(E/'search.json')
        for mutate in (lambda a:a['rows'].pop(),lambda a:a['rows'].reverse(),
                       lambda a:a['rows'][0].update(packed=11111),
                       lambda a:a['rows'][1].update(total=1),
                       lambda a:a['rows'][128].update(stream='00'*32),
                       lambda a:a['keys'][8].__setitem__(1,99),
                       lambda a:a['spectrum'][1].update(ticket=3),
                       lambda a:a.update(selected=122),lambda a:a.update(winner='00'*32)):
            d=deepcopy(data)
            mutate(d)
            with self.assertRaises(ValueError):
                witness(d,read(E/'weights.json'))

    def test_native_receipt(self):
        summary=summarize(E)
        self.assertEqual(summary,read(E/'summary.json'))
        self.assertEqual(summary['best']['sha'],read(E/'verified.json')['winner'])
        self.assertAlmostEqual(summary['cold_cpu']-summary['cached_cpu'],
                               summary['regeneration']['cpu'],places=5)
