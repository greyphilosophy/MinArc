"""Regression tests for OCA1 (3-stage APM/SSE + leaky diagonal Fisher) and --apm."""
import hashlib
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = [sys.executable, str(ROOT / "minarc.py")]
ONLINE = str(ROOT / "core" / "online")
JOINT_READ = str(ROOT / "core" / "joint_read")


class TestOCA1(unittest.TestCase):
    def test_native_and_joint_read_roundtrip(self):
        samples = {
            "text": (b"The quick brown fox jumps over the lazy dog.\n" * 60),
            "code": (b"int f(int x) { return x > 0 ? x * 2 + 1 : -x; }\n" * 40),
            "small": bytes(range(256)) * 2,
            "mixed": bytes(range(256)) * 8 + b"alpha beta gamma\n" * 50,
            "noise": random.Random(2027).randbytes(2048),
        }
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for name, data in samples.items():
                src = d / f"{name}.bin"
                pkt = d / f"{name}.oca"
                src.write_bytes(data)
                enc = subprocess.run([ONLINE, "apm", str(src)], capture_output=True, check=True)
                self.assertEqual(enc.stdout[:4], b"OCA1", name)
                self.assertEqual(int.from_bytes(enc.stdout[4:8], "little"), len(data), name)
                pkt.write_bytes(enc.stdout)
                dec = subprocess.run([ONLINE, "d", str(pkt)], capture_output=True, check=True)
                self.assertEqual(dec.stdout, data, f"online decode mismatch on {name}")
                jdec = subprocess.run([JOINT_READ, "d", str(pkt)], capture_output=True, check=True)
                self.assertEqual(jdec.stdout, data, f"joint_read decode mismatch on {name}")
                if name in ("text", "code", "mixed"):
                    exp = d / f"{name}.ocx"
                    subprocess.run([ONLINE, "pair", str(src), str(exp)], capture_output=True, check=True)
                    self.assertLessEqual(len(enc.stdout), exp.stat().st_size, name)

    def test_cli_flag_roundtrip_and_crc_rejection(self):
        data = (
            b"def compress(block):\n    return block.replace(b'foo', b'bar')\n" * 80
            + bytes(range(256)) * 4
        )
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d / "src"
            base = d / "base.min"
            apm = d / "apm.min"
            out = d / "out"
            src.write_bytes(data)
            subprocess.run([*CLI, "compress", str(src), str(base), "--no-joint"], check=True)
            subprocess.run([*CLI, "compress", str(src), str(apm), "--no-joint", "--apm"], check=True)
            self.assertLessEqual(apm.stat().st_size, base.stat().st_size)
            subprocess.run([*CLI, "decompress", str(apm), str(out)], check=True)
            self.assertEqual(out.read_bytes(), data)

            blob = bytearray(apm.read_bytes())
            if blob[88:92] == b"OCA1":
                blob[96] ^= 1
                blob[56:88] = hashlib.sha256(blob[88:]).digest()
                bad = d / "bad.min"
                bad.write_bytes(blob)
                bad_out = d / "bad.out"
                res = subprocess.run([*CLI, "decompress", str(bad), str(bad_out)], capture_output=True)
                self.assertNotEqual(res.returncode, 0)
                self.assertFalse(bad_out.exists())

    def test_cli_requires_experts(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d / "src"
            src.write_bytes(b"hello" * 50)
            for flag in ("--no-experts", "--general-only"):
                res = subprocess.run(
                    [*CLI, "compress", str(src), str(d / "o"), "--apm", flag],
                    capture_output=True,
                )
                self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
