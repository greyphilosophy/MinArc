import unittest
from . import run

class Port(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(run.model('base'), run.RASTER.read_text())
        for name in run.PLANS[1:]:
            if run.MASK[name]:
                self.assertIn("landmarks", run.model(name))

    def test_accounting(self):
        self.assertEqual(run.price(18253,14432),569632)
        self.assertEqual(run.price(18252,14433),569632)
        self.assertEqual(run.price(18252,14432),569631)
        for x in (-1,0,1,2,3):
            with self.assertRaises(ValueError):
                run.price(x,14432)

    def test_evidence(self):
        import json
        self.assertEqual(run.audit_results()['candidates'],4*len(run.PLANS))
        raw=(run.HERE/'results.json').read_text()
        replay=json.loads((run.HERE/'native.json').read_text())
        for field in ('packed','pic','total'):
            report=json.loads(raw)
            report['rows'][1][field]+=1
            with self.assertRaises(ValueError):
                run.verify(report,replay)
        with self.assertRaises(ValueError):
            run.verify(json.loads(raw),dict(replay,exact=False))

    def test_other_widths(self):
        import random
        import subprocess
        from pathlib import Path
        import tempfile
        # Use a tiny 2-byte-wide bitmap and a second, unrelated stride.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            run.init(root)
            flags=run.reader(root,True).split('#include "raster.h"')[0].replace('#include "composition.h"','')
            (root/'driver.cpp').write_text('#include <cstdio>\n'+flags+"""
#include "raster.h"
static unsigned char page[2048],stream[32768];
int main(int argc,char**){
 unsigned width=argc==1?2:32;
#ifdef PACK_FIELDS
 if(fread(page,1,sizeof page,stdin)!=sizeof page)return 1;
 raster::run(page,sizeof page,width,nullptr);
#else
 if(!fread(stream,1,sizeof stream,stdin))return 1;
 raster::run(page,sizeof page,width,stream);
 fwrite(page,1,sizeof page,stdout);
#endif
}
""")
            for name in run.PLANS[1:]:
                (root/'raster.h').write_text(run.model(name))
                for target in ('enc','dec'):
                    subprocess.run(['g++','-std=c++17','-O2','-fwrapv','-I',run.r.X,
                                    *(['-DPACK_FIELDS'] if target=='enc' else []),
                                    'driver.cpp','-o',target],cwd=root,check=True)
                for flags,data in [([],random.Random(88).randbytes(2048)),
                                   (['wide'],bytes(range(256))*8)]:
                    packet=subprocess.check_output([root/'enc',*flags],input=data)
                    self.assertEqual(subprocess.check_output([root/'dec',*flags],input=packet),data)

    def test_cross_evidence(self):
        import json
        rows=json.loads((run.HERE/'combined.json').read_text())
        replay=json.loads((run.HERE/'combined-native.json').read_text())
        with self.assertRaises(ValueError):
            run.verify(rows,dict(replay,sha='0'*64),True)
        rows['rows'][0],rows['rows'][1]=rows['rows'][1],rows['rows'][0]
        with self.assertRaises(ValueError):
            run.verify(rows,replay,True)
