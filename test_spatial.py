import subprocess
import tempfile
import unittest
from pathlib import Path
import minarc


class Spatial(unittest.TestCase):
    def test_geometry(self):
        import random
        rng = random.Random(9)
        for width in [39, 71]:
            row = rng.randbytes(width)
            data = b''.join(row[:-1]+bytes([i]) for i in range(128))
            with tempfile.TemporaryDirectory() as td:
                src = Path(td)/'input'
                src.write_bytes(data)
                result = subprocess.check_output([minarc.CORE/'spatial', 'detect', src])
                self.assertEqual(int(result), width)

    def test_dispatch(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, archive, dst = root/'src', root/'arc', root/'out'
            data = bytes(range(32))*256
            src.write_bytes(data)
            with patch.object(minarc, 'member', return_value=b'\0'+data):
                minarc.pack(src,archive,root,minarc.MIB,(),spatial=True)
            self.assertEqual(archive.read_bytes()[88:92],b'SPB1')
            minarc.recover(archive,dst,root,())
            self.assertEqual(dst.read_bytes(),data)
            with patch.object(minarc,'member',return_value=b'RR'):
                minarc.pack(src,archive,root,minarc.MIB,(),spatial=True)
            self.assertEqual(archive.read_bytes()[88:],b'RR')

    def test_packets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, packet = root/'src',root/'packet'
            raw=bytes(range(57))*81
            src.write_bytes(raw)
            exe=minarc.CORE/'spatial'
            for m in minarc.SPATIAL_MODES:
                data=subprocess.check_output([exe,'c',src,str(m)])
                packet.write_bytes(data)
                self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                for bad in (data[:-2],data+b'x',data[:8]+bytes(4)+data[12:],
                            data[:16]+b'\xff'+data[17:],data[:12]+bytes([data[12]^1])+data[13:]):
                    packet.write_bytes(bad)
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)

    def test_prices(self):
        import json
        prior = json.loads((minarc.ROOT/'evidence/distortion.json').read_text())
        receipt = json.loads((minarc.ROOT/'evidence/experts.json').read_text())
        self.assertEqual(prior['sha'],receipt['sha'])
        self.assertEqual([r['sha'] for r in prior['rows']],
                         [r['sha'] for r in receipt['rows'] if r['mode']<64])
        rows = receipt['rows']
        self.assertEqual([r["payload"] for r in rows[8:12]], [18046,17629,17472,17363])
        self.assertEqual([r["payload"] for r in rows[12:]], [17250,17312,17353,17281,17338,17139])
        self.assertEqual(receipt["minimum"],17244)
        self.assertEqual(tuple(r["mode"] for r in rows), minarc.SPATIAL_MODES[:18])
        overhead = minarc.HEADER.size + minarc.FRAME.size
        for r in rows:
            self.assertEqual(r['total'], overhead + 17 + r['payload'])
        self.assertEqual(receipt['minimum'], min([receipt['raw']+overhead+1] +
                                                  [r['total'] for r in rows]))

    def test_pixel_edges(self):
        import random
        rng = random.Random(271)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, packet = root/'src',root/'packet'
            exe = minarc.CORE/'spatial'
            # Two-byte rows exercise the smallest possible causal stride.
            for raw in [bytes(4096), b'\xff'*4096, rng.randbytes(2*2053)]:
                src.write_bytes(raw)
                for mode in (33,37):
                    wire = subprocess.check_output([exe,'c',src,str(mode)])
                    self.assertEqual(wire[16],mode)
                    packet.write_bytes(wire)
                    self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                    packet.write_bytes(wire[:16]+bytes([56])+wire[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)

    def test_symbols(self):
        self.assertIn(41,minarc.SPATIAL_MODES)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/'source'
            packet = Path(td)/'packet'
            glyph = [0,60,66,66,126,66,66,0,0]
            raw = b''.join(bytes([r,0])*6+bytes(1) for r in glyph)*35+bytes(26)
            src.write_bytes(raw)
            exe = minarc.CORE/'spatial'
            result = subprocess.run([exe,'c',src,'41'],capture_output=True,check=True)
            self.assertRegex(result.stderr,rb'symbols [1-9][0-9]* votes [1-9]')
            packet.write_bytes(result.stdout)
            self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)

    def test_spatial_selection(self):
        self.assertTrue(minarc.spatial_improves(b'a', b'bc'))
        self.assertFalse(minarc.spatial_improves(b'a', b'b'))
        self.assertFalse(minarc.spatial_improves(b'ab', b'c'))

    def test_distorted_symbols(self):
        self.assertIn(49, minarc.SPATIAL_MODES)
        shapes = ([60,66,66,126,66,66], [60,66,66,66,126,66,66],
                  [60,99,99,126,99,99], [60,66,70,126,66,66])
        rows = []
        for i in range(35):
            glyph = shapes[i%4]
            rows.extend(glyph)
            rows.extend([0]*(9-len(glyph)))
        raw = b''.join(bytes([r,0])*6+bytes(1) for r in rows)+bytes(26)
        with tempfile.TemporaryDirectory() as td:
            src,packet = Path(td)/'input',Path(td)/'packet'
            src.write_bytes(raw)
            exe = minarc.CORE/'spatial'
            result = subprocess.run([exe,'c',src,'49'],capture_output=True,check=True)
            self.assertRegex(result.stderr,rb'warped [1-9]')
            packet.write_bytes(result.stdout)
            self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)

    def test_five_offers(self):
        self.assertEqual(minarc.SPATIAL_MODES[12:18], (65,66,68,72,80,95))
        self.assertIn(97, minarc.SPATIAL_MODES)
        self.assertIn(120, minarc.SPATIAL_MODES)
        self.assertEqual(minarc.SPATIAL_MODES[22:28], tuple(range(110,116)))
        import random
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/'source'
            packet = Path(td)/'packet'
            exe = minarc.CORE/'spatial'
            for raw in (bytes(4096), random.Random(31).randbytes(4106),
                        bytes([0x88,0xf0,0x11,0x33])*1024):
                src.write_bytes(raw)
                for mode in minarc.SPATIAL_MODES[12:]:
                    wire = subprocess.check_output([exe,'c',src,str(mode)])
                    self.assertEqual(wire[16],mode)
                    packet.write_bytes(wire)
                    self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                for mode in (56,64,67,94,96,109,116,119,125,255):
                    packet.write_bytes(wire[:16]+bytes([mode])+wire[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)


class Routes(unittest.TestCase):
    def test_normal_forms(self):
        from itertools import product
        from optimization.spatial_routes import normalize, WIDTHS, run
        from optimization.frontier_check import verify_spatial
        shortest = {}
        for n in range(5):
            for ops in product('gGfF', repeat=n):
                p = ''.join(ops)
                q = normalize(p, 13)
                self.assertEqual(len(q), shortest.setdefault(q, n))
                self.assertEqual(normalize(q, 13), q)
        self.assertEqual(len(shortest), 8)
        for k in WIDTHS:
            cycle = '8'*(k//3) + ('','2','4')[k%3]
            self.assertEqual(normalize(cycle, k), '')
            self.assertEqual(normalize('g2G2', k), '4')
            for bad in ('g', '8', 'd', '2x2'):
                with self.assertRaises(ValueError):
                    verify_spatial(bad, '', k)
            data = bytes(range(251))*((1<<k)//251+1)
            a = run(data, k, 'g2G2')
            self.assertEqual(a, run(data, k, '4'))
            self.assertEqual(data, run(a, k, '4', True))

    def test_reader(self):
        from optimization.spatial_routes import candidates, decode
        raw = bytes(range(251))*33
        for p in candidates(raw):
            self.assertEqual(decode(p,len(raw)), raw)
        for bad in (p[:-1], p+b'x', b'\x02\x0b'+p[2:], b'\x02\x0c\x01x'+p[3:]):
            with self.assertRaises(ValueError):
                decode(bad,len(raw))

    def test_certificate(self):
        import json
        import re
        from optimization.spatial_routes import WIDTHS, menu
        def read(name):
            return json.loads((minarc.ROOT/'evidence'/name).read_text())
        old = read('experts.json')
        now = read('votes.json')
        routes = read('routes.json')
        self.assertEqual(old['sha'], now['sha'])
        self.assertEqual(routes['sha'], now['sha'])
        for prior, current in zip(old['rows'], now['rows']):
            for key in ('mode','total','sha','payload'):
                self.assertEqual(prior[key], current[key])
        self.assertEqual([x['mode'] for x in now['rows']], list(minarc.SPATIAL_MODES[:21]))
        self.assertEqual([(x['bits'],x['route']) for x in routes['rows']],
                         [(k,p) for k in WIDTHS if 1<<k <= now['raw'] for p in menu(k)])
        proof = (minarc.ROOT/'proofs/Spatial.lean').read_text().split('def routed : List Nat := ')[1]
        arrays = re.findall(r'\[[\d,\s]+\]', proof)
        self.assertEqual(json.loads(arrays[0]), [x['total'] for x in routes['rows']])
        self.assertEqual(json.loads(arrays[1]), [x['payload'] for x in now['rows'][18:]])
        self.assertTrue(all(x['payload']+105 == x['total'] for x in now['rows']))
        self.assertEqual(min([89+now['raw']] +
                             [x['total'] for x in now['rows']+routes['rows']]), 17225)

    def test_credit_certificate(self):
        import json
        import re
        root = minarc.ROOT/'evidence'
        bench = json.loads((root/'credit.json').read_text())
        reference = json.loads((root/'credit-paq.jsonl').read_text())
        old = json.loads((root/'partial.json').read_text())
        self.assertEqual(reference['sha'], bench['sha'])
        self.assertEqual(old['sha'], bench['sha'])
        self.assertEqual(bench['rows'][0]['sha'], old["rows"][1]['sha'])
        rows = bench['rows'][1:]
        self.assertEqual([r['mode'] for r in rows], list(minarc.SPATIAL_MODES[22:28]))
        screen = [tuple(map(int, line.split())) for line in
                  (root/'credit-screen.txt').read_text().splitlines()]
        self.assertEqual(screen[0], (0, 0, old['minimum']))
        self.assertEqual([(m,s) for m,s,n in screen[1:]],
                         [(m,s) for m in (1,2,4,8,16,31) for s in (1,4,16,64)])
        proof = (minarc.ROOT/'proofs/Spatial.lean').read_text().split('namespace SpatialCredit')[1]
        grid = json.loads(proof.split("def grid : List (List Nat) :=")[1].split("def bodies")[0])
        self.assertEqual([n for _,_,n in screen[1:]], sum(grid, []))
        bodies = json.loads(re.search(r'def bodies : List Nat := (\[.*\])',proof)[1])
        self.assertEqual(bodies,[r['payload'] for r in rows])
        for r,mask,rate in zip(rows,(1,2,4,8,16,31),(64,16,4,64,64,16)):
            self.assertEqual(min((n,s) for m,s,n in screen if m==mask),(r['total'],rate))
            self.assertEqual(r['total'],105+r['payload'])
        self.assertEqual(min([old['minimum']]+[r['total'] for r in rows]),17040)

    def test_contour_certificate(self):
        import json
        import re
        def receipt(name):
            return json.loads((minarc.ROOT/'evidence'/name).read_text())
        bench = receipt('contours.json')
        ref = receipt('contours-paq.jsonl')
        old = receipt('credit.json')
        self.assertEqual(bench['sha'],old['sha'])
        self.assertEqual(bench['sha'],ref['sha'])
        self.assertEqual(bench['rows'][0]['sha'],
                         next(r['sha'] for r in old['rows'] if r['mode']==114))
        rows = bench['rows'][1:]
        self.assertEqual([r['mode'] for r in rows],list(minarc.SPATIAL_MODES[28:]))
        self.assertTrue(all(r['width']==bench['rows'][0]['width'] and
                            not r['expanded'] and r['total']==105+r['payload'] for r in rows))
        proof = (minarc.ROOT/'proofs/Spatial.lean').read_text().split('namespace SpatialContour')[-1]
        bodies = json.loads(re.search(r'def bodies : List Nat := (\[.*\])',proof)[1])
        self.assertEqual(bodies,[r['payload'] for r in rows])
        self.assertEqual(min([old['minimum']]+[r['total'] for r in rows]),bench['minimum'])
        self.assertIn(f"offers.foldl Spatial.keep (88+1+513216) = {bench['minimum']} :=",proof)
        self.assertEqual(ref['archive']-bench['minimum'],302)
