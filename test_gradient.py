"""Check the six derivatives and replay all generated rate packets."""
from pathlib import Path
import struct
import zlib
import subprocess
import tempfile
import unittest

import minarc as m


class GradientTests(unittest.TestCase):
    def test_prices(self):
        import json
        from research.check_gradient import certificate
        def load(name):
            return json.loads((m.ROOT/'evidence'/name).read_text())['corpora']
        prev=load('arithmetic-fit.json')
        rows=load('decoded-gradient.json')
        self.assertEqual(set(rows), {'Calgary','Canterbury'})
        proof=(m.ROOT/'proofs/DecodedGradient.lean').read_text()
        for name,row in rows.items():
            self.assertTrue(row['challenger']['exact'])
            self.assertIn(certificate(name,row,prev[name]),proof)

    def test_jx_receipts(self):
        import json
        def evidence(stem):
            return json.loads((m.ROOT/'evidence'/(stem+'.json')).read_text())
        rows=evidence('jx-modes')['corpora']
        gradients=evidence('decoded-gradient')['corpora']
        images=evidence('image-models')['rows']
        proof=(m.ROOT/'proofs/JXModes.lean').read_text()
        self.assertEqual(set(rows),{'Calgary','Canterbury'})
        for name,row in rows.items():
            prior=gradients[name]
            image=next(r for r in images if r['source']==name)
            self.assertEqual(row['prior_sha256'],prior['selected_sha256'])
            self.assertEqual(row['input_sha256'],image['sha256'])
            baseline=image['parent_layout']['groups']
            base,fit=baseline[-2][3],baseline[-1][3]
            patch=image['archive_layout']['groups'][-2][3]
            grad=prior['streams'][-1]
            fixed=image['parent_layout']['overhead']
            terms=[88,fixed]+[g[3] for g in baseline[:-2]]
            total=sum(terms)+min(base,patch)+min(fit,grad)
            expr='+'.join(map(str,terms))
            self.assertIn(f'combined ({expr}) {base} {patch} {fit} {grad-6} = {total}',proof)
            for build,tag in [('main',17),('patched',41)]:
                r=row[build]
                self.assertEqual(r['groups'][:-2],baseline[:-2])
                self.assertEqual(r['groups'][-2:],
                    [[0,tag,baseline[-2][2],patch],[0,17,baseline[-1][2],grad]])
                self.assertEqual(r['archive_bytes'],total)
                self.assertEqual(r['decode']['output_sha256'],row['input_sha256'])
                self.assertTrue(r['exact'])
                self.assertAlmostEqual(r['staged_cpu'],row['inherited_cpu']+r['added_cpu'],5)

    def test_fit(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            test = d/'test'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            m.ROOT/'research/test_gradient.cpp','-lz','-o',test],check=True)
            subprocess.run([test,d],capture_output=True,check=True)
            def read(f):
                return subprocess.run([m.CORE/'joint_read','d',f],capture_output=True)
            for j in range(len(list(d.glob("[0-4]")))):
                result = read(d/str(j))
                self.assertEqual(result.returncode,0)
                self.assertEqual(result.stdout,(d/'raw').read_bytes())
            data=(d/"0").read_bytes()
            # New patch ID and historical double-17 layout. Width 8 selects the
            # raster patch, width 0 the six-rate ordinary learner.
            page=bytes([255,0,240,15,234,63,0,0])*512
            raw=page+(d/'raw').read_bytes()
            src=d/'mixed'
            src.write_bytes(raw)
            plan=struct.pack('<4sIIBIIII', b'JX01',len(raw),zlib.crc32(raw),
                             2,len(page),8,len(raw)-len(page),0)
            literal=struct.pack('<BBII',0,3,len(page),len(page))+page
            prior=plan+literal+data[21:]
            packet=m.image_upgrade(raw,src,prior,d,{})
            self.assertEqual(packet[len(plan)+1],41)
            self.assertEqual(data[22],17)
            self.assertTrue(packet.endswith(data[21:]))
            (d/'both').write_bytes(packet)
            legacy=bytearray(packet)
            legacy[len(plan)+1]=17
            (d/'legacy').write_bytes(legacy)
            # Patch replacement is per group. A retained legacy patch can
            # coexist with a new one and a final ordinary mode 17.
            raw3=page+raw
            plan3=struct.pack('<4sIIBIIIIII', b'JX01',len(raw3),zlib.crc32(raw3),
                              3,len(page),8,len(page),8,len(raw3)-2*len(page),0)
            patch_size=struct.unpack_from('<I',packet,len(plan)+6)[0]
            first=legacy[len(plan):len(plan)+10+patch_size]
            (d/'three').write_bytes(plan3+first+packet[len(plan):])
            for helper in ('joint','joint_read'):
                for name,expected in [('legacy',raw),('both',raw),('three',raw3)]:
                    out=subprocess.run([m.CORE/helper,'d',d/name],capture_output=True,check=True)
                    self.assertEqual(out.stdout,expected)
            for pos,value in [(22,41),(17,1),(22,18),(21,4),(27,9),(8,data[8]^1)]:
                bad = bytearray((d/'0').read_bytes())
                bad[pos] = value
                (d/'bad').write_bytes(bad)
                result = read(d/'bad')
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
