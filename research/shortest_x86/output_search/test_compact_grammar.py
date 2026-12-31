import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from compact_check import check
from compact_search import HERE, clock, command, definitions, measure
from test_sequence import fork


class CompactGrammar(unittest.TestCase):
    def test_contexts(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            command(w,'gcc','-O2','-Wall','-Werror','-fno-pie','-no-pie',
                    *definitions((1,1),0,2000000), HERE/'compact_probe.c',
                    HERE/'compact_grammar.S','-o','probe')
            command(w,'./probe')

    def test_unsupported_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            for plan in ((0,1),(1,0),(1,3)):
                with self.assertRaises(subprocess.CalledProcessError) as err:
                    subprocess.run(['gcc','-E','-DCOMPACT_GRAMMAR',
                                    *definitions(plan,0,1024),HERE/'predict.c'],
                                   cwd=tmp,capture_output=True,check=True)
                self.assertIn(b'Unsupported compact grammar',err.exception.stderr)

    def test_six_readers(self):
        data=b'abc'+fork()+b'after'
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'local'
            report=measure(data,out,1,clock())
            self.assertEqual(len(list(out.glob('*.run'))),6)
            self.assertFalse(list(out.glob('*.trace')))
            for case in report['cases']:
                for row in case['rows']:
                    self.assertEqual(row['output'],report['target'])
                    self.assertEqual(row['bytes'],sum(row[k] for k in
                                     ('headers','code','packet','trailer')))

    def test_certificate(self):
        ledger=(HERE/'compact.json').read_text()
        self.assertEqual(check(json.loads(ledger)),(HERE/'CompactPrice.lean').read_text())
        for key in ('trace','packet','replay','meter','price','coverage','winner'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                r=json.loads(ledger)
                case=r['cases'][-1]
                row=case['rows'][-1]
                if key=='trace': case['trace_sha']='0'*64
                if key=='packet': case['packet_sha']='0'*64
                if key=='replay': row['output']='0'*64
                if key=='meter': r['total']['user']=0
                if key=='price': row['code']-=1
                if key=='coverage': case['rows'].pop()
                if key=='winner': r['bytes']-=1
                check(r)


if __name__=='__main__':
    unittest.main()
