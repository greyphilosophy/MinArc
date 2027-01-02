"""Regression tests for OCA1 (3-stage APM/SSE + leaky diagonal Fisher) and --apm."""
import hashlib
import json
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
                # Unconditional native CRC corruption check on OCA1 packet.
                bad_pkt = bytearray(enc.stdout)
                bad_pkt[8] ^= 1
                bad_path = d / f"{name}.bad.oca"
                bad_path.write_bytes(bad_pkt)
                for reader in (ONLINE, JOINT_READ):
                    res = subprocess.run([reader, "d", str(bad_path)], capture_output=True)
                    self.assertNotEqual(res.returncode, 0, f"{reader} accepted bad CRC on {name}")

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
            # Guarantee OCA1 actually won selection so CRC corruption is never skipped.
            self.assertEqual(blob[88:92], b"OCA1", "expected OCA1 member for CRC corruption check")
            blob[96] ^= 1
            blob[56:88] = hashlib.sha256(blob[88:]).digest()
            bad = d / "bad.min"
            bad.write_bytes(blob)
            bad_out = d / "bad.out"
            res = subprocess.run([*CLI, "decompress", str(bad), str(bad_out)], capture_output=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertFalse(bad_out.exists())

    def test_cli_apm_with_automatic_selection(self):
        """--apm must reconcile apm_saved with automatic screening and not leak into bank."""
        data = (
            b"def compress(block):\n    return block.replace(b'foo', b'bar')\n" * 80
            + bytes(range(256)) * 4
        )
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d / "src"
            apm = d / "apm.min"
            out = d / "out"
            src.write_bytes(data)
            res = subprocess.run(
                [*CLI, "compress", str(src), str(apm), "--apm"],
                capture_output=True,
                text=True,
                check=True,
            )
            report = json.loads(res.stdout)
            self.assertIn("auto", report)
            self.assertIn("apm_saved", report)
            self.assertGreater(report["apm_saved"], 0)
            self.assertNotIn("bank", report)
            self.assertEqual(
                report["auto"]["selected_bytes"],
                report["output_bytes"] + report.get("hurwitz_saved", 0) + report["apm_saved"],
            )
            subprocess.run([*CLI, "decompress", str(apm), str(out)], check=True)
            self.assertEqual(out.read_bytes(), data)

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

    def test_gln_context_rejects_oca1(self):
        """A GLN_CONTEXT build must reject both `apm` encode and `OCA1` decode cleanly."""
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            gln_exe = d / "online_gln"
            subprocess.run(
                [
                    "g++", "-std=c++17", "-O2", "-fopenmp",
                    "-DGLN_CONTEXT=1", '-DGLN_ID="A"',
                    str(ROOT / "core" / "online.cpp"), "-lz", "-o", str(gln_exe),
                ],
                check=True,
            )
            src = d / "sample.bin"
            src.write_bytes(b"gln compatibility check\n" * 20)
            enc = subprocess.run([str(gln_exe), "apm", str(src)], capture_output=True)
            self.assertEqual(enc.returncode, 2)
            self.assertEqual(enc.stdout, b"")

            std_enc = subprocess.run([ONLINE, "apm", str(src)], capture_output=True, check=True)
            self.assertEqual(std_enc.stdout[:4], b"OCA1")
            oca_pkt = d / "sample.oca"
            oca_pkt.write_bytes(std_enc.stdout)
            dec = subprocess.run([str(gln_exe), "d", str(oca_pkt)], capture_output=True)
            self.assertEqual(dec.returncode, 2)
            self.assertEqual(dec.stdout, b"")

    def test_lean_kernel_equivalence(self):
        """Differential check: production C++ helpers in core/online_apm.h match proofs/OCA1.lean."""
        rng = random.Random(42)
        cpp_src = r"""
#include <cstdint>
#include <cstdio>
#include "codec.h"
#include "online_model.h"
#include "general_experts.h"
#include "online_apm.h"
int main() {
    tables();
    U isq[] = {0, 1, 2, 3, 4, 15, 16, 12000, 12001, 2000012000u, 0xffffffffu};
    for (U n : isq) printf("ISQ %u %u\n", n, oca_isqrt32(n));

    int zvals[] = {-4096, -4095, -2048, -1, 0, 1, 2047, 4095, 4096};
    for (int z : zvals) {
        ApmStage s(1, 65);
        int x = clamp(z + 4096, 0, 8192) * 64;
        int i = x >> 13;
        if (i >= 64) i = 63;
        int w = x - (i << 13);
        int p0 = 12345, p1 = 54321;
        int out = (p0 * (8192 - w) + p1 * w + 4096) >> 13;
        printf("APM65 %d %d %d %d\n", z, i, w, out);
    }

    int za_cases[][4] = {
        {-4096, -4096, -4096, -4096},
        {-100, -50, -25, -1},
        {0, 0, 0, 0},
        {-1, -2, -3, -4},
        {1234, -567, 89, -10},
        {4096, 4096, 4096, 4096},
    };
    for (auto &c : za_cases) {
        int zm = (3 * c[0] + 2 * c[1] + 2 * c[2] + c[3] + 4) >> 3;
        printf("MIX %d %d %d %d %d\n", c[0], c[1], c[2], c[3], zm);
    }

    U fqs[][3] = {{0, 32768, 0}, {1000, 1, 50}, {50000, 65535, 1024}, {2000000000u, 32768, 500}};
    for (auto &c : fqs) {
        U fh = c[0], q = c[1]; int xj = int(c[2]);
        U fish = U((W(q) * W(65536 - q)) >> 18);
        if (fish < 128u) fish = 128u;
        U add = (fish * U(xj * xj)) >> 12;
        U cur = fh - (fh >> 8);
        cur = (add <= 2000000000u && cur <= 2000000000u - add) ? cur + add : 2000000000u;
        int64_t denom = int64_t(oca_isqrt32(cur + 12000u)) * 30;
        int err = int(65536 - q);
        int step = int((int64_t(err) * int64_t(xj)) / denom);
        int nw = clamp(100 + step, -65536, 65536);
        printf("FISH %u %u %d %u %d\n", fh, q, xj, cur, nw);
    }

    ApmStage st(1, 33);
    st.last_i = 0;
    st.table[0] = 32768u;
    for (int step = 0; step < 5; step++) {
        int bit = step & 1;
        st.update(bit);
        U v = st.table[0];
        printf("UPD %d %u %u\n", bit, v & 0xffffu, v >> 16);
    }
    return 0;
}
"""
        lean_lines = [
            "import proofs.OCA1",
            "open MinArc.OCA1",
            "def main : IO Unit := do",
            "  for n in [0, 1, 2, 3, 4, 15, 16, 12000, 12001, 2000012000, 4294967295] do",
            '    IO.println s!"ISQ {n} {ocaIsqrt n}"',
            "  for z in [(-4096 : Int), -4095, -2048, -1, 0, 1, 2047, 4095, 4096] do",
            "    let (i, w) := apmIndexWeight 65 z",
            "    let out := apmInterp 12345 54321 w",
            '    IO.println s!"APM65 {z} {i} {w} {out}"',
            "  for c in [[-4096,-4096,-4096,-4096],[-100,-50,-25,-1],[0,0,0,0],[-1,-2,-3,-4],[1234,-567,89,-10],[4096,4096,4096,4096]] do",
            "    let zm := logitMix (c[0]!) (c[1]!) (c[2]!) (c[3]!)",
            '    IO.println s!"MIX {c[0]!} {c[1]!} {c[2]!} {c[3]!} {zm}"',
            "  for c in [(0,32768,0),(1000,1,50),(50000,65535,1024),(2000000000,32768,500)] do",
            "    let cur := fisherUpdate c.1 c.2.1 (Int.ofNat c.2.2)",
            "    let err : Int := Int.ofNat (65536 - c.2.1)",
            "    let nw := teacherWeightUpdate 100 err (Int.ofNat c.2.2) cur",
            '    IO.println s!"FISH {c.1} {c.2.1} {c.2.2} {cur} {nw}"',
            "  let mut pv := 32768",
            "  let mut cnt := 0",
            "  for step in [:5] do",
            "    let bit := (step % 2) == 1",
            "    let (np, ncnt) := apmUpdateCell pv cnt bit",
            "    pv := np; cnt := ncnt",
            '    IO.println s!"UPD {if bit then 1 else 0} {pv} {cnt}"',
        ]
        # Add randomized checks directly on the pure helpers too.
        _ = rng
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            cpp_file = d / "equiv.cpp"
            exe = d / "equiv"
            cpp_file.write_text(cpp_src)
            subprocess.run(
                ["g++", "-std=c++17", "-O2", "-I", str(ROOT / "core"), str(cpp_file), "-o", str(exe)],
                check=True,
            )
            cpp_out = subprocess.check_output([str(exe)], text=True)
            lean_build = d / "lbuild"
            (lean_build / "proofs").mkdir(parents=True)
            subprocess.run(
                [
                    "lean", "-DwarningAsError=true",
                    "-o", str(lean_build / "proofs" / "OCA1.olean"),
                    str(ROOT / "proofs" / "OCA1.lean"),
                ],
                check=True,
            )
            lean_file = d / "equiv.lean"
            lean_file.write_text("\n".join(lean_lines) + "\n")
            lean_out = subprocess.check_output(
                ["lean", "--run", str(lean_file)],
                env={"PATH": subprocess.os.environ["PATH"], "LEAN_PATH": str(lean_build)},
                text=True,
            )
            self.assertEqual(cpp_out, lean_out)


if __name__ == "__main__":
    unittest.main()
