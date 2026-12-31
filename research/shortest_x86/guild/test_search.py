"""Cross-check actual C++ features and reject incomplete or repriced ledgers."""
from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from . import check
from .search import HERE, PLANS, model


class GuildSearch(unittest.TestCase):
    def test_features(self):
        rng=random.Random(127)
        cases=[(rng.getrandbits(32),prefix) for prefix in range(1,256)]
        source=['#include <cstdio>', 'using U=unsigned;',
                'int main(){U hist,p;while(scanf("%u%u",&hist,&p)==2){',
                'struct {U prefix;} ppm{p}; float features[18]={};']
        for name in PLANS:
            cpp=model(name)[0]
            start=cpp.index('U shift=31-__builtin_clz(ppm.prefix)')
            end=cpp.index('features[16]*=2.f;',start)
            source.extend(['{features[17]=0;',cpp[start:end],
                           'printf("%d ",int(features[17]*64));'])
        source.append('}}')
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            (w/'test.cpp').write_text('\n'.join(source))
            subprocess.run(['g++','-std=c++17','-O2','test.cpp','-o','test'],cwd=w,check=True)
            values=subprocess.check_output([w/'test'],input=''.join(
                f'{h} {p}\n' for h,p in cases),text=True)
        got=iter(map(int,values.split()))
        for hist,prefix in cases:
            shift=prefix.bit_length()-1
            past=hist>>shift
            for op,tap in PLANS.values():
                k={'':8,'g':1,'f':2}[op]
                table=[x^(x>>k) for x in range(256)]
                a,b,c=[table[(past>>j)&255] for j in (0,8,16)]
                def pred(x,y):
                    return (tap*x-(tap-1)*y)%256
                forecast=table.index(pred(a,b))
                vote=1 if (forecast>>(7-shift))&1 else -1
                if (forecast+256)>>(8-shift)==prefix:
                    vote*=8
                if a==pred(b,c):
                    vote*=4
                self.assertEqual(next(got),vote)
        self.assertIsNone(next(got,None))

    def test_frozen(self):
        check.verify()
        first,second=[json.loads((HERE/name).read_text()) for name in ('report.json','feedback.json')]
        for mutate in (lambda d:d['batch']['rows'].pop(),
                       lambda d:d['batch']['rows'][0].update(total=1),
                       lambda d:d['selected'].reverse(),
                       lambda d:d.update(winner='00'*32)):
            trial=deepcopy(second)
            mutate(trial)
            with self.assertRaises(ValueError):
                check.validate(first,trial)

    def test_misleading_header(self):
        from research.bench_guild import samples
        from hashlib import sha256
        for key,old,new in [('lanes',8995,1391),('waves',12664,2289)]:
            row=json.loads((HERE/(key+'.json')).read_text())
            self.assertEqual(row['input_sha256'],sha256(bytes(8192)+dict(samples())[key]).hexdigest())
            self.assertEqual(check.standalone(row),old)
            self.assertEqual(row['output_bytes'],new)

    def test_archive(self):
        from . import archive
        from ..champions.universe import TARGET
        report=json.loads((HERE/'archive.json').read_text())
        self.assertEqual(list(report['prices']),list(archive.gc.menu()))
        self.assertEqual((HERE/'Archive.lean').read_text(),archive.certificate(report))
        self.assertEqual(report['frame'],archive.HEADER.size+archive.FRAME.size)
        dec=json.loads((HERE/'decode.json').read_text())
        self.assertEqual(dec['input_bytes'],report['encode']['output_bytes'])
        self.assertEqual(dec['output_bytes'],3141622)
        self.assertEqual(dec['output_sha256'],TARGET)

    def test_direct_menu(self):
        from optimization import sfx
        row=json.loads((HERE/'lanes.json').read_text())
        rows=row['candidates'][-9:]
        self.assertEqual([r['name'] for r in rows[:3]],['guildLz','guildOrder0','guildOrder1'])
        row['candidates']=rows
        row['claim']=sfx.statement(row['input_bytes'],rows,0,guild_only=True)
        self.assertIn('checkNumerical (fun _ => [])',row['claim'])
        self.assertEqual(check.standalone(row,guild_only=True),8995)
        with self.assertRaises(ValueError):
            check.standalone(row)

    def test_direct_calgary(self):
        from ..champions.universe import TARGET
        row=json.loads((HERE/'direct.json').read_text())
        self.assertEqual((row['input_bytes'],row['input_sha256']),(3141622,TARGET))
        self.assertEqual(len(row['candidates']),9)
        self.assertTrue(all(r['replay']['wall']>0 for r in row['candidates']))
        self.assertLessEqual(row['output_bytes'],check.standalone(row,guild_only=True))
        self.assertEqual((HERE/'Direct.lean').read_text(),'import proofs.SFX\n'+row['claim']+'\n')
