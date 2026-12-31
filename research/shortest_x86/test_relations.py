import copy
import tempfile
import unittest

import relations as t


class Relations(unittest.TestCase):
    def test_reject(self):
        a = t.receipt(12)
        t.check(a)
        for bad in (lambda x:x['rows'].pop(),lambda x:x['sample']['rows'].pop(),
                    lambda x:x.update(index=9),lambda x:x['rows'][2].update(key=0),
                    lambda x:x['verified'].update(output_sha256=''),
                    lambda x:x['rows'][4].update(main=1),lambda x:x['cpu'].update(total=0)):
            b = copy.deepcopy(a)
            bad(b)
            with self.assertRaises(ValueError):
                t.check(b)

    def test_tie(self):
        a = t.receipt(12)
        for pick in t.finalists(a['sample']['rows']):
            rows = [r for r in a['sample']['rows'] if r['mode']==pick['mode']]
            self.assertTrue(all((pick['main'],-pick['rate'])<=(r['main'],-r['rate']) for r in rows))

    def test_synthetic(self):
        # Include edits, changes of numeric fields and small alphabet translations.
        with tempfile.TemporaryDirectory() as tmp:
            w = t.Path(tmp)
            src = b'abcdef12: abcdef13: abcdeX13: abcdefX13: bcdefg24: '
            bits = [(b>>i)&1 for b in src for i in reversed(range(8))]
            n = t.SAMPLE
            trace = b''.join((2*(128+((i*31)%3800))+bits[i%len(bits)]).to_bytes(2,'little')
                             for i in range(n))
            (w/str(n)).write_bytes(trace)
            a = t.screen(w)
            self.assertEqual(len(a['rows']),16)
            for m in range(1,6):
                self.assertTrue(any(r['digest']!=a['rows'][0]['digest']
                                    for r in a['rows'] if r['mode']==m))


if __name__=='__main__':
    unittest.main()
