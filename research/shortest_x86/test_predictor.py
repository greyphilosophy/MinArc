import importlib.util
from pathlib import Path
import tempfile
import unittest
from pasqda.schedule import context_program, mixers


class Schedules(unittest.TestCase):
    def test_shared_fields(self):
        fields, rows = context_program('t0.u(hh(a,++k,b)); t1.u(hh(b,a,a,i++));')
        self.assertEqual(fields, ['a','b'])
        self.assertEqual(rows, [[1,255,2,0],[2,1,1,255]])

    def test_masks(self):
        body = ''.join(f't{c}.u(hh(i++,a'+('&j' if i>=18 else '')+'));'
                       for i,c in enumerate('0123456789abcdefghijklmnopqrstuvw'))
        fields, rows = context_program(body+' j/=4; j/=4;',True)
        self.assertEqual(fields,['a','a&63','a&15','a&3'])
        self.assertEqual([r[1] for r in rows],[1]*18+[2]*5+[3]*5+[4]*5)

    def test_fail_closed(self):
        for src in ('t1.u(hh(x));','t0.u(hh(a,b,c,d,e));'):
            with self.assertRaises(ValueError):
                context_program(src)
        with self.assertRaises(ValueError):
            mixers('m0.p(c);'*12)

    @unittest.skipUnless(importlib.util.find_spec('iced_x86'),'requires requirements-x86.txt')
    def test_trace(self):
        from predictor import compare
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/'ref', Path(tmp)/'optimized'
            for left,right in [(b'',b''),(b'a',b'a'),(b'ab',b'ac'),(b'ab',b'abcd')]:
                a.write_bytes(left)
                b.write_bytes(right)
                with self.assertRaises(ValueError):
                    compare(a,b)
            b.write_bytes(b'ab')
            self.assertEqual(compare(a,b)['decisions'],1)

    @unittest.skipUnless(importlib.util.find_spec('iced_x86'),'requires requirements-x86.txt')
    def test_selection_and_rejection(self):
        import predictor
        from unittest.mock import patch

        sizes = {None:100, 0:100, 1:90}
        def build(raw, index, trace):
            return bytes(sizes[index]), dict(i=index,total=sizes[index],code=10,
                                            payload=50,other=sizes[index]-60)
        def replay(blob,row,target,trace=None):
            if trace:
                trace.write_bytes(b'ab' if row['i'] is None else target)
        with patch.object(predictor,'EXPECTED_DECISIONS',1), \
             patch.object(predictor,'OPTIONS',('','-x')), \
             patch.object(predictor,'compile_image',lambda raw,i,trace=False:build(raw,i,trace)), \
             patch.object(predictor,'replay',replay), patch.object(predictor,'prove'):
            image,row = predictor.optimize(b'',b'ab')
            self.assertEqual((len(image),row['selected']),(90,1))
            with self.assertRaises(ValueError):
                predictor.optimize(b'',b'ac')
            sizes[1] = 100
            self.assertIsNone(predictor.optimize(b'',b'ab')[1]['selected'])
