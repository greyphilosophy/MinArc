import importlib.util
import unittest
from pasqda.pack import pack


class Historical(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('iced_x86'),'requires requirements-x86.txt')
    def test_reject_before_unpack(self):
        import historical
        with self.assertRaises(ValueError):
            historical.extract(b'HA')

    def test_table(self):
        def example(n):
            rows=','.join(['{'+str(n)+',513,1,2,3,4,cu,du}']*256)
            words=','.join(['"word"']*223)
            return ('static E t[]; Counter::E Counter::t[]={'+rows+'};'
                    'char* di[225]={0,'+words+'};')
        result=pack(example(1023))
        self.assertIn('packed[]={255,1,1,2,3,4,235,',result)
        self.assertIn('word\\0word',result)
        with self.assertRaises(ValueError):
            pack(example(1024))
