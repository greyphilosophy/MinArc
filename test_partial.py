import subprocess
import tempfile
import unittest
from pathlib import Path

import minarc


class PartialShapes(unittest.TestCase):
    def test_early(self):
        # Prime height and separate vertical rules give an unambiguous
        # stride. The two one-row marks cannot pass the old threshold.
        self.assertIn(101, minarc.SPATIAL_MODES)
        with tempfile.TemporaryDirectory() as td:
            src, packet = Path(td)/'source', Path(td)/'packet'
            raw = b''.join(b'\xfe\x0f\xc0\x22\x44\x99\x7e\x00' + bytes([b, 0])*4 for i in range(64)
                           for b in [0, 24, 0, 60 if i % 3 else 28]) + bytes(16)
            src.write_bytes(raw)
            exe = minarc.CORE/'spatial'
            run = subprocess.run([exe,'c',src,'101'], check=True, capture_output=True)
            self.assertEqual(run.stdout[16], 101)
            self.assertEqual(int.from_bytes(run.stdout[8:12], "little"), 16)
            self.assertIn(b'symbols 0 votes 0', run.stderr)
            for tag in (b'additional', b'partial', b'early', b'detached', b'adapted'):
                self.assertRegex(run.stderr, tag + rb' [1-9]')
            packet.write_bytes(run.stdout)
            self.assertEqual(subprocess.check_output([exe,'d',packet]), raw)

    def test_new_mode_replay(self):
        import random
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, wire = root/'src', root/'wire'
            exe = minarc.CORE/'spatial'
            for raw in (b'\x00'*4096, b'\xff'*4096, random.Random(125).randbytes(4106)):
                src.write_bytes(raw)
                encoded = subprocess.check_output([exe,'c',src,'101'])
                self.assertEqual(encoded[16],101)
                wire.write_bytes(encoded)
                self.assertEqual(subprocess.check_output([exe,'d',wire]), raw)
                for mode in (100,102):
                    wire.write_bytes(encoded[:16]+bytes([mode])+encoded[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',wire],capture_output=True).returncode,0)

    def test_retain(self):
        for old, new, wins in [(17,16,True),(17,17,False),(17,18,False)]:
            self.assertEqual(minarc.spatial_improves(bytes(new),bytes(old)),wins)

    def test_certificate(self):
        import json
        base = minarc.ROOT
        current = json.loads((base/'evidence/partial.json').read_text())
        old = json.loads((base/current['prior']).read_text())
        self.assertEqual(current['sha'],old['sha'])
        self.assertEqual(current['raw'],old['raw'])
        rows = {r['mode']:r for r in old['rows']}
        self.assertEqual([r['mode'] for r in current['rows']], [98,101])
        for r in current['rows']:
            if r['mode'] in rows:
                self.assertEqual(rows[r['mode']]['sha'],r['sha'])
            rows[r['mode']]=r
        self.assertEqual(tuple(rows),minarc.SPATIAL_MODES[:22])
        overhead = minarc.HEADER.size+minarc.FRAME.size
        for r in rows.values():
            self.assertEqual(r['total'],overhead+17+r['payload'])
        self.assertEqual(rows[101]['width'], rows[98]['width'])
        self.assertLess(rows[101]['total'], rows[98]['total'])
        self.assertTrue(all(not r['expanded'] for r in current['rows']))
        self.assertEqual(current['reader'], (json.loads(
            (base/'evidence/partial-controls.json').read_text())['mixed']['reader']))
        routes = json.loads((base/'evidence/routes.json').read_text())
        self.assertEqual(routes['sha'], current['sha'])
        prices = [r['total'] for r in list(rows.values()) + routes['rows']]
        minimum = min([old['raw']+1+overhead] + prices)
        self.assertEqual(current['minimum'],minimum)
        proof = (base/'proofs/Spatial.lean').read_text().split('namespace PartialShapes')[-1]
        self.assertIn(f"def body : Nat := {rows[101]['payload']}\n",proof)
        self.assertIn(f"offers.foldl Spatial.keep (88+1+513216) = {minimum} :=",proof)
