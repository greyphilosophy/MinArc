from hashlib import sha256
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
from .certificate import certificate
from .experiment import HERE, MODES, generate, header
from .profile import band


def trunc(x, d):
    return x//d if x>=0 else -((-x)//d)


def reference(raw, mode):
    """Independent reference with an explicit flag for a live repeat."""
    a,b,split,rate=mode
    biases={}
    n=prev=0
    out=bytearray()
    for c in raw:
        live=n>0
        for k in reversed(range(8)):
            p=(len(out)*7919+13)%32768
            pred=p
            if live:
                bit=(prev>>k)&1
                q=p if bit else 32767-p
                key=(band(n,a,b),k,bool(split and q>=16384))
                w=biases.get(key,0)
                q+=trunc(min(q,32767-q)*w,1048576)
                pred=q if bit else 32767-q
                live=bit==((c>>k)&1)
                error=(32767 if live else 0)-q
                biases[key]=min(1048576,max(-1048576,w+trunc(error,rate)))
            out.extend(pred.to_bytes(2,'little'))
        n=n+1 if prev==c else 1
        prev=c
    return out


class Runs(unittest.TestCase):
    def test_stream(self):
        data=bytes(1030)+bytes(range(256))*2+b'\xff'*1200+b'xyzzy'
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/'model'
            for mode in MODES:
                src=header(mode)+"""
#include <cstdio>
int main(){
    unsigned index=0;
    for (int c; (c=getchar())!=EOF;){
        for(int k=7;k>=0;k--){
            unsigned p=(index*7919+13)%32768;
            unsigned q=runmodel::predict(p);
            putchar(q&255); putchar(q>>8);
            runmodel::learn((c>>k)&1);
            index+=2;
        }
    }
}
"""
                subprocess.run(['g++','-O2','-Wall','-Werror','-std=c++17','-x','c++',
                                '-','-o',exe],input=src.encode(),check=True)
                actual=subprocess.check_output([exe],input=data)
                self.assertEqual(sha256(actual).digest(),sha256(reference(data,mode)).digest())

    def test_injection(self):
        for mode in MODES:
            source,_=generate(mode)
            self.assertEqual(source.count('runmodel::predict('),1)
            self.assertEqual(source.count('runmodel::learn('),1)
        with self.assertRaises(ValueError):
            header((1,1,0,0))

    def test_profile(self):
        stats=json.loads((HERE/'profile.json').read_text())
        totals=[]
        for groups in stats['groups'].values():
            sums=[sum(col) for col in zip(*groups.values())]
            self.assertEqual(sums[0],18022496//8-1)
            totals.append(tuple(sums))
        self.assertEqual(len(set(totals)),1)
        self.assertEqual([band(n,2,256) for n in [1,2,511,512,1023,1024]],[0,1,1,2,2,3])

    def test_certificate(self):
        report=json.loads((HERE/'results.json').read_text())
        rows=report['posterior']
        self.assertEqual(certificate(report),(HERE/'Prices.lean').read_text())
        rows[1]['images'][0]['packed']+=1
        with self.assertRaises(ValueError):
            certificate(report)
        rows[1]['images'][0]['packed']-=1
        rows[1]['native']['output']=''
        with self.assertRaises(ValueError):
            certificate(report)
        with self.assertRaises(ValueError):
            certificate(dict(report,clocks=report['clocks'][:-1]))
