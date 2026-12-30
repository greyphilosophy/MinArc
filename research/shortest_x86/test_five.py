import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pasqda.optimal import columns, MENU, table


class Tables(unittest.TestCase):
    def example(self):
        data = bytearray(7*256)
        for j,start in zip((2,4,6),(217,214,214)):
            data[7*start+j] = 1
        return ('packed[]={'+','.join(map(str,data))+'};'
                'for(auto &r:Counter::t){} char*q=words;')

    def test_layouts(self):
        src = self.example()
        for i,n in enumerate((1792,1150,1147)):
            got = table(src,i).split('{')[1].split('}')[0]
            self.assertEqual(len(got.split(',')),n)
        with self.assertRaises(ValueError):
            columns(src.replace('0,0,0','0,0,1',1))
        self.assertEqual(len(set(MENU)),36)


@unittest.skipUnless(importlib.util.find_spec('iced_x86'),'requires requirements-x86.txt')
class Observations(unittest.TestCase):
    def test_reject_traces(self):
        import five
        with tempfile.TemporaryDirectory() as folder, patch.object(five,'EXPECTED_DECISIONS',1):
            a,b = Path(folder)/'a',Path(folder)/'b'
            a.write_bytes(b'ab')
            for data in [b'ab', b'ab'+bytes(512), b'ab'+bytes([2])+bytes(511),
                         b'ab'+bytes([0,1])+bytes(510), b'ac'+bytes([1])+bytes(511)]:
                b.write_bytes(data)
                with self.assertRaises(ValueError):
                    five.inspect_trace(a,b)
            b.write_bytes(b'ab'+bytes([1,0])*255+bytes(2))
            self.assertEqual(five.inspect_trace(a,b)['missing'],[255])

    def test_incomplete(self):
        import five
        with self.assertRaises(ValueError):
            five.prove(dict(candidates=[dict(key=MENU[0])],selected=0))
