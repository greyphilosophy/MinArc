"""Offline checks for the search, component prices and replay receipts."""
import hashlib
import unittest
from . import audit, change, universe, replay, page, search, bank, seidel
from .audit import read


class UniverseTests(unittest.TestCase):
    def test_board(self):
        entries=list(universe.entries())
        self.assertEqual(len(entries),29)
        self.assertEqual(len({r['author'] for r in entries}),11)
        self.assertEqual(sum(bool(r['url']) for r in entries),24)
        self.assertEqual(sum(bool(r['archive']) for r in entries),10)
        self.assertIsNone(universe.match_archive(bytes(511909)))
        self.assertEqual(entries[-1]['price'],511909)

    def test_unsupported(self):
        with self.assertRaises(KeyError):
            universe.gap(513986)
        with self.assertRaises((ValueError,KeyError)):
            universe.verify_output({})

    def test_prices(self):
        for target in (561481,529104,511909):
            self.assertEqual(sum(universe.gap(target)),571239-target)
        self.assertEqual(universe.gap(511909),(58060,1270))

    def test_data(self):
        rows=audit.candidates()
        self.assertEqual(len(rows),81)
        self.assertEqual(audit.certificate(rows),(audit.HERE/'Ledger.lean').read_text())
        self.assertEqual(min(rows)[1],replay.select()[2]['sha'])

    def test_replay(self):
        receipt=read('cached')
        self.assertFalse(receipt['native'])
        self.assertTrue(receipt['exact'])
        self.assertEqual(receipt['sha'],min(audit.candidates())[1])
        self.assertEqual(receipt['output'],universe.TARGET)
        self.assertEqual(receipt['size'],3141622)

    def test_mutation(self):
        for name,field in [('cross','packed'),('page','pic'),('bank','geo'),
                           ('seidel','total'),('compact','total')]:
            with self.subTest(name=name):
                data=read(name)
                row=data if name=='seidel' else data['rows'][0]
                row[field]+=1
                with self.assertRaises(ValueError):
                    audit.candidates(lambda n:data if name==n else read(n))

    def test_schedule_digest(self):
        grid=read('compact')
        row=grid['trials'][1][1][1]
        row[1]=2 if row[1]!=2 else 4
        with self.assertRaises(ValueError):
            audit.candidates(lambda n:grid if n=='compact' else read(n))

    def test_nested_include(self):
        import tempfile
        from pathlib import Path
        from . import project, anneal
        with tempfile.TemporaryDirectory() as temp:
            w=Path(temp)
            spans=read('compact')['trials'][2][1]
            project.bind(w,spans)
            self.assertEqual((w/'composition.h').read_bytes(),(audit.r.X/'composition.h').read_bytes())
            self.assertEqual((w/'learned.inc').read_text(),anneal.learned(spans))

    def test_coverage(self):
        data=read('compact')
        data['trials'][0][1][1][0]+=1
        with self.assertRaises(ValueError):
            audit.schedules(data['trials'],9)

    def test_gate(self):
        self.assertEqual(list(change.monitor([2]*10000)),[])
        hits=list(change.monitor([2]*4096+[16]*40+[1]*4056+[16]*60))
        self.assertEqual(len(hits),2)
        self.assertGreaterEqual(hits[1]-hits[0],4097)

    def test_complete_trace(self):
        lanes=read('change')['lanes']
        self.assertEqual(sum(x['bytes'] for x in lanes)*8,18022496)
        for x in lanes:
            self.assertEqual(x['triggers'],len(x['positions']))
            self.assertTrue(all(b-a>=4097 for a,b in zip(x['positions'],x['positions'][1:])))

    def test_source(self):
        self.assertEqual(len(set(map(search.source,search.PLANS))),10)
        self.assertEqual(len(set(map(page.model,range(4)))),4)
        self.assertIn('other.train',bank.spec((2,16,2)))
        self.assertIn('struct Fit',seidel.header(read('seidel')['best']))
        self.assertEqual(hashlib.sha256((audit.HERE/'standings.tsv').read_bytes()).hexdigest(),
                         'e3aa3b75e732f2a340ed4b894f1c0e04fd3dfe1b94f020671257f68339dce94e')

    def test_epstein(self):
        rows=(audit.HERE/'geo.txt').read_text().splitlines()[1:-1]
        self.assertEqual([int(x.split()[4]) for x in rows],[37205,37254,37266,37305,37247,37504])
        self.assertTrue(all(x.endswith('exact') for x in rows))
