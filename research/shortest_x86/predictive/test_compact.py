from pathlib import Path
import subprocess
import tempfile
import unittest

from .compact import specialize
from .compact_audit import HERE, archived, validate


class Compact(unittest.TestCase):
    def test_prices(self):
        groups = archived()
        self.assertEqual(validate(groups),dict(plain=569539,trim=569167,control=569148))
        for mode in groups:
            changed = archived()
            changed[mode]['rows'][0]['packed'] += 1
            changed[mode]['rows'][0]['total'] += 1
            with self.assertRaises(ValueError):
                validate(changed)

    def test_specializations(self):
        # Exercise the emitted expressions with every key and probability.
        body = """
struct { unsigned hist; } post;
post.hist=k;
U8 c=0;
for(int i=0;i<8;i++){
unsigned key=((post.hist>>i)&255);
U3 b=0,mid=0;
if(b!=expected)return 1;
post.hist=2*post.hist+(i&1);
}
"""
        src = """
#include "context.h"
using U3=unsigned;
using U8=unsigned char;
int main(){
for(unsigned k=0;k<256;k++)
for(unsigned raw=0;raw<32768;raw++){
int s=k<6?8:k<239?0:k==239?64:2;
unsigned expected=Context::adjust(raw,s,true)*2+1;
"""
        for place in ('byte','bit'):
            for order in ('low','high'):
                for sign in ('delta','branch'):
                    src += '{'+specialize(body,(place,order,sign))+'}'
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'check'
            subprocess.run(['g++','-O2','-I',HERE,'-x','c++','-','-o',exe],
                           input=src+'}}',text=True,check=True)
            subprocess.run([exe],check=True)
