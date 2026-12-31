"""Exercise every rate law including actual reader replay and selection."""
from pathlib import Path
import random
import tempfile
import unittest

from rate import POLICIES, build
from predict import HERE, command


class RateTest(unittest.TestCase):
    def test_all_readers(self):
        rng = random.Random(435)
        target = b'word ' * 4096 + rng.randbytes(8192) + bytes(range(256))*4
        seen = set()
        with tempfile.TemporaryDirectory() as tmp:
            for key, name in enumerate(POLICIES):
                with self.subTest(name=name):
                    image, row = build(Path(tmp), target, target, 9, False, policy=key,
                                       gains=[9,6,3] if key==9 else None)
                    self.assertEqual(len(image), row['packet']+row['overhead'])
                    seen.add(row['sha'])
        self.assertEqual(len(seen),len(POLICIES))

    def test_prefix_search(self):
        from specialize import screen
        s = screen(b'abc123' * 128, [(3,6,6),(9,3,6)])
        self.assertEqual(s['best'],min(s['rows'],key=lambda row:row['packet'])['gains'])

    def test_invalid_combinations(self):
        for model, tokenized, policy in [(9,True,1),(3,False,1),(9,False,9)]:
            with self.assertRaises(ValueError):
                build(None,b'a',b'a',model,tokenized,policy=policy)

    def test_competition(self):
        # Equal initial costs choose the control. A good forecast then
        # becomes the next leader, without access to the next actual bit.
        harness = r"""
        #define main unused_main
        #include "predict.c"
        #undef main
        int main(void) {
            init();
            int x[] = {128};
            model(1,0)[0]=4096;
            model(2,0)[0]=-4096;
            if (choose(1,256,x,1)!=2048) return 1;
            compete(1,256,x,1,1);
            if (!(loss[1]<loss[0] && loss[0]<loss[2])) return 2;
            int p=choose(1,256,x,1);
            if (p!=forecast[1] || p==forecast[0]) return 3;
            for (int i=0;i<10000;++i) {
                choose(1,256,x,1);
                compete(1,256,x,1,i%2);
                for (int j=0;j<3;++j) if (loss[j]>6291456) return 4;
            }
            return 0;
        }
        """
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work/'competition.c').write_text(harness)
            command(work,'gcc','-I',HERE,'-DPOLICY=7','-DENCODE','-DSIZE=1',
                    '-DORDER=0','-DBITS=12','-DRATE=13','-DMIX=3','-DEXTRA=0',
                    'competition.c','-o','competition')
            command(work,'./competition')


if __name__ == '__main__':
    unittest.main()
