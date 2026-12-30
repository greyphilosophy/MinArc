"""Compile the actual inverse and force every proposed tag through the encoder."""
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.discovery import bench


class Discovery(unittest.TestCase):
    def test_all(self):
        ops = [op for _, family in bench.menu() for op in family]
        self.assertEqual(len(set(ops)), 162)
        source = r"""
#include <array>
#include <cstdio>
using U=unsigned;
using B=unsigned char;
constexpr U pad=0, OPERATOR_PLAN=0;
int main(){
  U LENGTH;
  std::array<B,16384> data_bytes;
  B packet[3];
  while (scanf("%u:",&LENGTH)==1) {
    if (LENGTH>16384 || fread(packet,1,3,stdin)!=3 ||
        fread(data_bytes.data(),1,LENGTH,stdin)!=LENGTH) return 1;
#include "inverse.inc"
    fwrite(data_bytes.data(),1,LENGTH,stdout);
  }
}
"""
        rng = random.Random(13)
        cases = bytearray()
        want = bytearray()
        for size in (1, 127, 257, 16384):
            raw = rng.randbytes(size)
            for op in ops:
                # Force the tagged residual to win the proxy comparison.
                forced = [(name, [op]) for name in bench.FAMILIES]
                with patch.object(bench, 'menu', return_value=forced), patch.object(
                        bench.zlib, 'compress', side_effect=[b'x']+[b'']*4):
                    _, data, plan, _ = bench.discover(raw)[-1]
                self.assertEqual(plan, bytes(op))
                cases.extend(f'{size}:'.encode()+plan+data)
                want.extend(raw)
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'test'
            subprocess.run(['g++', '-O2', '-I', Path(__file__).parent,
                            '-x', 'c++', '-', '-o', exe], input=source.encode(), check=True)
            self.assertEqual(subprocess.check_output([exe], input=cases), want)


if __name__ == '__main__':
    unittest.main()
