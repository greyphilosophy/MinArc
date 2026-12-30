import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from .functions import PREFIX, ROOT, inflate, schedule


class FunctionTests(unittest.TestCase):
    def test_inflate(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            head = PREFIX + struct.pack("<BIB", 1, 3, 0)
            self.assertEqual(inflate(head+zlib.compress(b"abc"), work), b"\0abc")
            for body in (head, head+zlib.compress(b"abc")+b"!", head+zlib.compress(b"abcd"),
                         PREFIX+b"\0"*5+b"\1\0", PREFIX+b"\3"*6):
                with self.assertRaises(ValueError):
                    inflate(body, work)

    def test_shared_activation(self):
        # Neither gain pays six bytes independently. Both pages use one entry.
        fits = [(4, b"\0\1\0\1\0", b"new", 1)]*2
        wire, data, row = schedule([b"old"]*2, fits, 0)
        self.assertEqual((row["definitions"], row["changed"]), (1, 2))
        self.assertEqual((data, len(wire)), (b"newnew", 9))
        self.assertEqual(schedule([b"old"], fits[:1], 0)[0], b"\0")

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "optional search dependency")
    def test_inferred_slope_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            raw, packet, output = [work/name for name in ("raw", "packet", "output")]
            x = 0
            data = bytearray()
            for _ in range(3000):
                x = (3*x+7) % 256
                data.append(x)
            raw.write_bytes(data)
            cli = [sys.executable, ROOT/"minarc.py"]
            result = json.loads(subprocess.check_output(
                cli+["abstract", raw, packet, "--functions"]))
            report = result["abstraction"]
            winner = report["menu"][report["winner"]]
            self.assertLess(winner["total"], report["menu"][2]["total"])
            self.assertTrue(report["schedules"][winner["route"]]["programs"][0]["code"]
                            .startswith("00010003"))
            subprocess.run(cli+["decompress", packet, output], check=True,
                           stdout=subprocess.DEVNULL)
            self.assertEqual(raw.read_bytes(), output.read_bytes())

    def test_algebraic_fold(self):
        from .functions import fold_xor
        first = struct.pack("<BHBB", 1, 216, 1, 0)
        doubled = struct.pack("<BHBB", 1, 432, 1, 0)
        summary = dict(programs=[dict(code=(first*2).hex(), calls=3)], function_bytes=11)
        prefix = PREFIX + struct.pack("<BIB", 0, 1, 1)
        data = prefix + bytes([2]) + first*2 + b"\1X"
        shortened, row = fold_xor(data, summary)
        self.assertEqual(shortened, prefix + b"\1" + doubled + b"\1X")
        self.assertEqual(row["function_bytes"], 6)
        self.assertIsNone(fold_xor(shortened, row))

    def test_recursive_folding(self):
        from .functions import fold_xor
        layer = struct.pack("<BHBB", 1, 3, 1, 0)
        code = layer*8
        summary = dict(programs=[dict(code=code.hex(), calls=9)], function_bytes=41)
        wire = PREFIX + struct.pack("<BIB", 0, 1, 1) + bytes([8]) + code + b"\1X"
        compact, row = fold_xor(wire, summary)
        self.assertEqual(row["programs"][0]["code"], "0118000100")
        self.assertEqual(len(wire)-len(compact), 35)
        self.assertEqual(compact[-2:], b"\1X")

    def test_depth_bounds(self):
        for depth in (0, 33, 255):
            wire = PREFIX + struct.pack("<BIBB", 0, 1, 1, depth) + bytes(5*depth+2)
            with self.assertRaises(ValueError):
                inflate(wire, None)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "optional search dependency")
    def test_beyond_two(self):
        import numpy as np
        from .functions import explore
        rng = np.random.default_rng(21)
        x = rng.choice([0]*9+[1,255], 3500).astype(np.uint8)
        for _ in range(6):
            x = x.cumsum(dtype=np.uint8)
        trace = explore(np, x.tobytes(), 8)
        self.assertGreater(trace[-1][0], trace[1][0])
        self.assertGreater(len(trace[-1][1]), 10)
        self.assertTrue(all(a[0] <= b[0] for a, b in zip(trace, trace[1:])))
        with tempfile.TemporaryDirectory() as tmp:
            raw, packet, out = [Path(tmp)/name for name in ("raw", "program", "restored")]
            raw.write_bytes(x.tobytes())
            cli = [sys.executable, ROOT/"minarc.py"]
            result = json.loads(subprocess.check_output(
                cli+["abstract", raw, packet, "--functions", "--function-depth", "8"]))
            report = result["abstraction"]
            shallow = min(r["total"] for r in report["menu"] if
                          r["route"] in ("literal", "identity", "single", "depth2", "strong2"))
            self.assertLess(report["total"], shallow)
            subprocess.run(cli+["decompress", packet, out], check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(raw.read_bytes(), out.read_bytes())
