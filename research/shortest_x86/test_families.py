"""Small tests independent of Calgary and the historical compressor."""
from collections import Counter
import copy
from itertools import product
import json
import subprocess
import tempfile
import unittest

import families as fam


def unsort(last,primary=None):
    order = sorted(range(len(last)),key=last.__getitem__)
    lf = {row:i for i,row in enumerate(order)}
    out = bytearray()
    if primary is not None:
        for _ in last:
            out.append(last[primary])
            primary = lf[primary]
    else:
        for i in range(len(last)):
            while i in lf:
                out.append(last[i])
                i = lf.pop(i)
    return bytes(reversed(out))


class Families(unittest.TestCase):
    def test_basis(self):
        kernels = set()
        for name,_,table in fam.projections():
            self.assertEqual(Counter(table),Counter({i:4 for i in range(8)}))
            if name=='linear':
                kernels.add(tuple(i for i,x in enumerate(table) if not x))
        self.assertEqual(len(kernels),155)

    def test_sorting(self):
        for n in range(1,9):
            for bits in product(range(2),repeat=n):
                raw = bytes(bits)
                self.assertEqual(b''.join(fam.lyndon(raw)),raw)
                for mode in (False,True):
                    last,code = fam.reorder(raw,mode)
                    primary = None if mode else int(code.split('U j=')[1].split(';')[0])
                    self.assertEqual(unsort(last,primary),raw)

    def test_readers(self):
        raw = bytes((i*109+i//19)&255 for i in range(fam.EXTRA))
        with tempfile.TemporaryDirectory() as root:
            for _,key,data,code in fam.header_tests(raw):
                with self.subTest(key=key):
                    src = '''#include <stdio.h>
typedef unsigned char B;
typedef unsigned U;
#define FILTER_HEADERS 4800
int main(void){
    B p[FILTER_HEADERS];
    if(fread(p,1,sizeof p,stdin)!=sizeof p)return 2;
''' + code + '''
    fwrite(p,1,sizeof p,stdout);
}
'''
                    subprocess.run(['gcc','-Oz','-xc','-'],input=src.encode(),cwd=root,check=True)
                    self.assertEqual(subprocess.check_output(['./a.out'],input=data,cwd=root),raw)

    def test_receipt(self):
        data = json.loads((fam.HERE/'round11.json').read_text())
        fam.check(data)
        for field in ['pic','packed','reader','total','key']:
            bad = copy.deepcopy(data)
            bad['rows'][0][field] += 1
            with self.assertRaises(ValueError):
                fam.check(bad)
        for change in [lambda a: a['rows'].pop(), lambda a: a['replays'].pop(),
                       lambda a: a['pictures'].pop(),
                       lambda a: a.update(index=0),lambda a: a['cpu'].update(total=0),
                       lambda a: a['replays'][0].update(output_sha256='')]:
            bad = copy.deepcopy(data)
            change(bad)
            with self.assertRaises(ValueError):
                fam.check(bad)


if __name__=='__main__':
    unittest.main()
