import json
import os
import subprocess
import tempfile
from pathlib import Path
import unittest
from .bench import code, order, select


class TestFib(unittest.TestCase):
    def test_words(self):
        for n in range(1, 9):
            bits = bin(code(n))[2:][::-1]
            self.assertEqual(bits.find('11'), len(bits)-2)
            self.assertEqual(sum(w for w,b in zip([1,2,3,5,8], bits[:-1]) if b=='1'), n)

    def test_search(self):
        for n in range(1, 25):
            self.assertEqual(sorted(order(0,n)), list(range(n)))
        for price in (9,10,11):
            self.assertEqual(select(10,[price]), (min(10,price), int(price<10)))

    def test_bracket(self):
        from .bench import bracket
        for center in range(8):
            self.assertEqual(bracket(lambda i: abs(i-center)), center)
        self.assertIn(bracket(lambda _: 1), range(8))

    def test_reader(self):
        from .bench import specialize, JOINT
        source = '#define SIX_WINDOWS\n' + specialize((JOINT/'router.h').read_text())
        source += """
#include <cassert>
static clocks::Router r;
int main(){
"""
        for i in range(8):
            word = code(i+1)
            for mode in range(2):
                index = word | (mode << word.bit_length())
                source += f'r.init({index}); assert(r.extrapolate=={mode});\n'
                for j,w in enumerate((4,7,11,18,29,47)):
                    source += f'assert(r.windows[{j}]=={w*4**i});\n'
        source += """
    r.update(3,7);
    r.update(-2,7);
    assert(r.sums[5]==1);
    r.update(-1,7);
    assert(r.sums[5]==-3);
}
"""
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'test'
            subprocess.run(['g++','-x','c++','-','-o',exe],input=source,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_corrupt(self):
        from .bench import HERE, validate
        for edit in (lambda d: d['rows'].pop(),
                     lambda d: d['rows'][0].update(mask=0),
                     lambda d: d.update(packed=0),
                     lambda d: d['rows'][0]['cells'][0].pop()):
            data = json.loads((HERE/'results.json').read_text())
            edit(data)
            with self.assertRaises(ValueError):
                validate(data)

    @unittest.skipUnless(os.getenv('PROOF_LEAN'),'set PROOF_LEAN')
    def test_certificate(self):
        from .bench import HERE, audit
        report = audit(json.loads((HERE/'results.json').read_text()))
        self.assertEqual((report['minimum'],report['fibonacci']), (569173,571023))
