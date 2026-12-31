import tempfile
import unittest
from pathlib import Path

from grammar_search import definitions
from sequence_search import GRID, build, region
from test_sequence import fork


class Grammars(unittest.TestCase):
    def test_delayed_learning(self):
        from predict import HERE, command
        source = r"""
        typedef unsigned U;
        static U hash(U x) { return x; }
        #define HISTORY 16
        #define RELATION 1
        #include "learned.h"
        int main(void) {
            U h[3];
            if (strongest((U[]){1,1,1})!=0 || strongest((U[]){1,2,3})!=2) return 1;
            for (U j=0; j<200; ++j) {
                grammar(h,0,4*j+2,0x1234,0,0);
                grammar(h,0,4*j+4,0x4000+j,0,0);
                if (j>50 && ((h[0]>>20)&3)==1) return 0;
            }
            return 2;
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            (w/"probe.c").write_text(source)
            command(w,"gcc","-I",HERE,"probe.c","-o","probe")
            command(w,"./probe")

    def test_bounds(self):
        data=fork()
        self.assertEqual(region(b'abc'+data+b'xyz'),(3,len(data)))
        for blob in (data[:-1],data[:-28]+bytes(28),data[:16],b'abc'):
            with self.assertRaises(ValueError):
                region(blob)

    def test_native(self):
        data=b'abc'+fork()+b'after'
        with tempfile.TemporaryDirectory() as tmp:
            for plan in GRID:
                with self.subTest(plan=plan):
                    build(Path(tmp),data,data,9,False,definitions=definitions(plan,*region(data)))


if __name__=='__main__':
    unittest.main()
