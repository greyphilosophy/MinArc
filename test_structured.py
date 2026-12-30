import unittest
from optimization.structured import order, records, row_width, grammar, expand

class Structured(unittest.TestCase):
    def test_order(self):
        blocks=[b'abc'*200,b'xxx'*100,bytes(range(256))*2]
        self.assertEqual(sorted(order(blocks)),list(range(3)))

    def test_records(self):
        block=(bytes(32)+bytes.fromhex('42123400')*100)*8
        runs=records(block)
        self.assertEqual(sum(runs),len(block))
        self.assertEqual(runs[:4],[32,400,32,400])

    def test_width(self):
        row=bytes(range(64))
        self.assertEqual(row_width(row*64),64)

    def test_recursive(self):
        for data in (bytes(range(256)),b'abcd'*128,b'a'*512):
            self.assertEqual(expand(grammar(data)),data)
        self.assertLess(len(grammar(b'abcd'*128)),80)

    def test_split(self):
        from optimization.structured import split
        for bad in ([0,3],[2],[],[True,2],[-1,4]):
            with self.assertRaises(ValueError):
                split(b'abc',bad)

    def test_images(self):
        import minarc, subprocess, tempfile
        from pathlib import Path
        from optimization.structured import variants,NAMES
        blocks=[b'plain data'*10, (bytes(32)+bytes.fromhex('42123400')*100)*8,
                bytes(range(64))*64]
        data=b''.join(blocks)
        with tempfile.TemporaryDirectory() as td:
            w=Path(td)
            names=[]
            for name,price in variants(data,list(map(len,blocks)),w,minarc.outcomes):
                self.assertEqual(subprocess.check_output([w/'image'],cwd='/',env={}),data)
                if name=='spatial':
                    self.assertGreater(price['raster'],0)
                names.append(name)
            self.assertEqual(tuple(names),NAMES)

    def test_rank_boundary_and_literal_tags(self):
        from pathlib import Path
        import tempfile
        from optimization.structured import prepare
        from optimization.sfx import tool
        data=bytes.fromhex('3fd00000 40100000 bfd00000 c0100000 f0000001 f0000002 45ffff00')*400
        with tempfile.TemporaryDirectory() as td:
            w=Path(td)
            prepare(w)
            packet=tool(w,'./fields','encode',str(len(data)),data=data)
            self.assertEqual(tool(w,'./fields','decode',str(len(data)),data=packet),data)

    def test_calgary_certificate(self):
        import json
        from optimization.sfx import ROOT, choose, statement, tool
        report=json.loads((ROOT/'evidence/structured-sfx.json').read_text())
        rows=report['candidates']
        for r in rows:
            self.assertEqual(r['payload']+r['reader'],r['bytes'])
            if 'program_bytes' in r:
                self.assertEqual(r['payload'],r['ocsw']+r['raster'])
                self.assertLessEqual(r['program_bytes'],r['reader'])
        i=choose([r['bytes'] for r in rows])
        self.assertEqual(rows[i]['name'],report['winner'])
        self.assertEqual(rows[i]['bytes'],report['output_bytes'])
        claim=statement(report['input_bytes'],rows,i,True)
        self.assertEqual(claim,report['claim'])
        source=(ROOT/'proofs/SFX.lean').read_text()+'\n'+claim+'\n'
        tool(ROOT,'lean','-DwarningAsError=true','--stdin',data=source.encode())

    def test_causal_certificate(self):
        import json
        from optimization.sfx import ROOT, choose, statement, tool
        report=json.loads((ROOT/'evidence/causal-sfx.json').read_text())
        prior=json.loads((ROOT/'evidence/structured-sfx.json').read_text())
        rows=report['candidates']
        self.assertEqual(report['input_sha256'],prior['input_sha256'])
        self.assertEqual(rows[:-5],prior['candidates'])
        for r in rows[-5:]:
            self.assertEqual(r['guidance_bytes']+r['arithmetic_bytes']+r['side_bytes'],r['payload'])
            self.assertEqual(r['payload']+r['reader'],r['bytes'])
            self.assertLessEqual(r['program_bytes'],r['reader'])
        i=choose([r['bytes'] for r in rows])
        self.assertEqual(rows[i]['name'],report['winner'])
        self.assertEqual(rows[i]['bytes'],report['output_bytes'])
        self.assertEqual(rows[i]['sha256'],report['output_sha256'])
        claim=statement(report['input_bytes'],rows,i,True,True)
        self.assertEqual(claim,report['claim'])
        source=(ROOT/'proofs/SFX.lean').read_text()+'\n'+claim+'\n'
        tool(ROOT,'lean','-DwarningAsError=true','--stdin',data=source.encode())
