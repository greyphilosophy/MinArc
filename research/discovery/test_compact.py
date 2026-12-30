"""Regression checks for the bounded compact reader certificate."""
import json
from pathlib import Path
import unittest

from .compact import certificate, schedule_ids, WIDTHS

HERE = Path(__file__).resolve().parent


class Compact(unittest.TestCase):
    def test_ledger(self):
        report = json.loads((HERE/'compact.json').read_text())
        self.assertEqual((HERE/'CompactCalgary.lean').read_text(),
                         'import Compact\n'+certificate(report))
        self.assertEqual(sorted(report['schedules']),schedule_ids())
        self.assertEqual(len(report['rows']),211)
        self.assertEqual(report['recovered'],report['source'])
        self.assertEqual(report['control'],
                         json.loads((HERE/'calibration.json').read_text())['rows'][21]['sha256'])
        options = {(sid,k,p) for sid in schedule_ids() for k in range(5) for p in range(2)}
        self.assertEqual({(x['sid'],x['key'],x['profile']) for x in report['rows']},
                         options|{('4',-1,-1)})
        self.assertEqual(min(report['rows'],key=lambda row:row['total']),report['winner'])
        for row in report['rows']:
            sid = row['sid']
            bits = report['checks'][sid]['bits']
            self.assertEqual(report['schedules'][sid]['stream'],(bits+39)//8)
            self.assertEqual(row['total'],(bits+39)//8 + 107 + row['reader'])
            if sid!='4':
                self.assertEqual(report['bounds'][sid]['bits'],bits)
                w=WIDTHS[int(sid[1])]
                self.assertEqual(report['bounds'][sid]['rows'],(report['size']+w-1)//w)

    def test_assembly_and_parities(self):
        # Run the five native implementations on every relevant history.
        import subprocess
        import tempfile
        src = r"""
#include <algorithm>
#include <array>
#include <cstdint>
using namespace std;
using U=uint32_t;
using B=unsigned char;
using W=uint64_t;
#include "compact.h"
int main(){
    for(U h=0;h<256;h++){
        U expected=compact::direct(h);
        if(expected!=compact::getKey<1>(h) || expected!=compact::getKey<2>(h)
           || expected!=compact::getKey<3>(h) || expected!=compact::getKey<4>(h))return 1;
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/'test'
            subprocess.run(['g++','-std=c++17','-Oz','-no-pie','-fno-pie','-I',HERE,
                            '-x','c++','-','-o',exe],input=src.encode(),check=True)
            subprocess.run([exe],check=True)
