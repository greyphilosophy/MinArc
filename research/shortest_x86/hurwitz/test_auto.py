import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import minarc
from optimization import hurwitz as hz


class AutomaticHurwitz(unittest.TestCase):
    def test_policy(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            raw=b'abc'*25
            (root/'src').write_bytes(raw)
            for name,flags in [('default',[]),('legacy',['--no-hurwitz']),
                               ('off',['--no-auto']),('full',['--hurwitz'])]:
                cmd=[sys.executable,minarc.ROOT/'minarc.py','compress','src',name,*flags]
                report=json.loads(subprocess.check_output(cmd,cwd=root))
                self.assertEqual('hurwitz_screen' in report,name=='default')
                minarc.recover(root/name,root/'out',root,())
                self.assertEqual((root/'out').read_bytes(),raw)
            self.assertEqual((root/'default').read_bytes(),(root/'full').read_bytes())
            self.assertEqual((root/'legacy').read_bytes(),(root/'off').read_bytes())
            self.assertLess((root/'default').stat().st_size,(root/'legacy').stat().st_size)

    def test_boundaries(self):
        self.assertEqual(hz.shortlist(bytes(range(100))),())
        self.assertEqual(hz.shortlist(b'abababababababab'),(2,3))
        self.assertEqual(hz.shortlist(b'aaaaabbbb'),(7,4))
        # Eight pairs, one duplicate. Exactly 1/8 is admitted.
        self.assertEqual(hz.shortlist(b'abcdefgab'),(2,3))
        self.assertEqual(hz.shortlist(b'abcdefghab'),())
        with patch.object(hz,'encode',side_effect=AssertionError('unnecessary trial')):
            for data,old in [(bytes(15),bytes(10)),(bytes(256),bytes(16)),
                             (bytes(32),bytes(6)),(bytes(hz.LIMIT+1),bytes(1000000)),
                             (random.Random(9123).randbytes(8192),bytes(8193))]:
                self.assertIs(hz.screen(data,old)[0],old)

    def test_prefix_is_only_a_schedule(self):
        raw=b'ab'*4096
        old=bytes(1024)
        with patch.object(hz,'encode',return_value=bytes(512)) as enc:
            selected,r=hz.screen(raw,old)
            self.assertIs(selected,old)
            self.assertEqual(enc.call_count,2)
            self.assertEqual(r['trials'],[])
        # Promising prefix, full member ties or loses. Never replace it.
        for n in (1024,1025):
            with patch.object(hz,'encode',side_effect=[bytes(256),bytes(128),bytes(n)]):
                selected,r=hz.screen(raw,old)
                self.assertIs(selected,old)
                self.assertEqual(r['trials'],[(3,n)])
        with patch.object(hz,'encode',return_value=b'bad'),patch.object(hz,'decode',return_value=b''):
            with self.assertRaisesRegex(ValueError,'replay'):
                hz.screen(raw,old)

    def test_full_win_and_reset(self):
        for raw in (b'abc'*3000,b'\x0c'*5000+b'\xff'*2000):
            old=b'\0'+raw
            winner,r=hz.screen(raw,old)
            self.assertEqual(r['reason'],'verified_win')
            self.assertEqual(len(r['probes']),2)
            self.assertEqual(len(r['trials']),1)
            self.assertEqual(hz.decode(winner,len(raw)),raw)
            self.assertLess(len(winner),len(old))

    def test_mixed_members(self):
        raw=b'Q'*minarc.MIB+b'abc'*25
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src,wire,out=(root/x for x in ('src','wire','out'))
            src.write_bytes(raw)
            stats={}
            fmt=minarc.pack(src,wire,root,minarc.MIB,(),automatic=True,stats=stats)
            self.assertEqual(fmt,'MNAC')
            self.assertEqual([r['reason'] for r in stats['hurwitz_screen']],
                             ['size_or_ratio','verified_win'])
            self.assertEqual(stats['auto']['selected_bytes']-stats['hurwitz_saved'],
                             wire.stat().st_size)
            minarc.recover(wire,out,root,())
            self.assertEqual(out.read_bytes(),raw)

    def test_measured_prices(self):
        root=Path(__file__).resolve().parent
        rows=json.loads((root/'automatic.json').read_text())['rows']
        prices=[]
        for row in rows:
            sizes=[]
            for key in ('base','auto','full'):
                self.assertEqual(row[key]['decode']['output_sha256'],row['sha'])
                sizes.append(row[key]['encode']['output_bytes'])
            self.assertEqual(sizes,sorted(sizes,reverse=True))
            if sizes[0]==sizes[1]:
                self.assertEqual(row['base']['encode']['output_sha256'],
                                 row['auto']['encode']['output_sha256'])
            prices.append('('+','.join(map(str,sizes))+')')
        self.assertIn('['+','.join(prices)+']',
                      ''.join((root/'Automatic.lean').read_text().split()))

    def test_calgary_receipt(self):
        from .search import CORPUS
        row=json.loads(Path(__file__).with_name('auto-calgary.json').read_text())['rows'][0]
        self.assertEqual(row['sha'],CORPUS)
        for key in ('base','auto','full'):
            self.assertEqual(row[key]['decode']['output_sha256'],CORPUS)
            self.assertEqual(row[key]['encode']['output_bytes'],621806)
            self.assertEqual(row[key]['encode']['output_sha256'],row['base']['encode']['output_sha256'])
        screen,=row['auto']['screen']
        self.assertEqual(screen['trials'],[])
        self.assertEqual(screen['probes'],[[2,2358],[3,2498]])
        self.assertEqual(screen['reason'],'weak_prefix')
