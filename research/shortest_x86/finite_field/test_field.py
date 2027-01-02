import json
import subprocess
import tempfile
import unittest

from .audit import HERE, certify


class TestField(unittest.TestCase):
    def test_certificates(self):
        rows = json.loads((HERE/'results.json').read_text())
        self.assertEqual(certify(rows), (HERE/'Prices.lean').read_text())
        rows[1]['stream'] += 1
        with self.assertRaises(ValueError):
            certify(rows)

    def test_rolling_window(self):
        # Compare the actual C++ predictor with a fresh fit at every bit.
        program = """
#include "field.h"
#include <cstdio>
int main() {
    for(int b;(b=getchar())!=EOF;observe(b))
        printf("%u %u\\n",adjust(16384,32768),adjust(32768,65536));
}
"""
        bits = [0]*50 + [0,1,1]*30 + [1,0,0,1,1,1,0]*20 + list(range(2))*40
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-I',HERE,'-x','c++','-','-o','probe'],
                           cwd=d, input=program.encode(),check=True)
            lines = subprocess.check_output(['./probe'],cwd=d,input=bytes(bits)).splitlines()
        self.assertEqual(len(lines),len(bits))
        for i,line in enumerate(lines):
            def predict(m,j):
                return sum(bits[j-k-1] for k in range(3) if m & (1<<k)) % 2
            expected = [16384,32768]
            if i >= 35:
                e,m = min((sum(predict(m,j) != bits[j] for j in range(i-32,i)),m)
                          for m in range(8))
                if e <= 2:
                    weight = 33-e if predict(m,i) else 1+e
                    expected = [(15*p + weight*2*p//34 + 8)//16 for p in expected]
            self.assertEqual(list(map(int,line.split())), expected)
