import json
import sqlite3
import tempfile
import unittest
import zlib
from pathlib import Path

from optimization.guild import compare, read_run


class GuildTests(unittest.TestCase):
    def setUp(self):
        self.context = dict(visit_parents=[None, 0], fast_header=2,
                            slow=[dict(codec='predict', path=[], price=61,
                                       cpu=[0, 0, .01, .02])])
        self.layers = dict(topology=[[None, None, 'root'], [0, 'delta', 'child']],
                           description_complexity=[[0, 'raw', 120], [1, 'zip', 90]],
                           computational_cost=[[0]*4, [0, 0, .03, .01]])
        self.receipt = dict(root='root', exact=True, total=55, outer_header=2,
                            packet_bytes=53, header=13, coefficients=16, residual=24,
                            plan=[0, 2, 0], skip=1, encode_ns=100, decode_ns=200)

    def test_slow_wins_then_refinement(self):
        result = compare(self.context, self.layers, self.receipt)
        self.assertEqual(result['mapped']['visit'], 1)
        self.assertEqual(result['with_slow']['bytes'], 61)
        self.assertEqual(result['recommended']['origin'], 'smith')
        self.assertEqual(result['saved_bytes'], 35)
        self.assertEqual(result['recommended']['plan'], [0, 2, 0])

    def test_old_win_and_tie(self):
        for price in (90, 91):
            self.context['slow'][0]['price'] = price
            result = compare(self.context, self.layers)
            self.assertEqual(result['recommended'], result['mapped'])
        self.context['slow'][0]['price'] = 55
        self.assertEqual(compare(self.context, self.layers, self.receipt)
                         ['recommended']['origin'], 'slow')

    def test_reject_unusable_receipts(self):
        for change in (dict(root='other'), dict(exact=False), dict(total=1),
                       dict(outer_header=1, total=54), dict(residual=-1),
                       dict(plan=None), dict(packet_bytes=True)):
            with self.subTest(change=change):
                self.assertEqual(compare(self.context, self.layers, self.receipt | change)
                                 ['recommended']['origin'], 'slow')

    def test_fused_total_already_includes_tables(self):
        self.context['fused_minarc'] = dict(codec='zip', path=['swap'], total=540,
                                            table_bytes=512, header_bytes=3)
        self.layers['description_complexity'] = [[0, 'raw', 600], [1, 'zip', 550]]
        del self.context['slow']
        self.assertEqual(compare(self.context, self.layers)['saved_bytes'], 10)

        self.context['fused_minarc']['total'] = 1
        self.assertEqual(compare(self.context, self.layers)['saved_bytes'], 0)

    def test_recover_selected_slow_packet(self):
        raw = b'xyz' * 40
        packet = b'Z' + zlib.compress(raw)
        self.context['slow'] = [dict(codec='zlib', path=[], price=len(packet)),
                                dict(codec='other', path=[], price=100)]
        result = compare(self.context, self.layers)
        winner = result['recommended']
        self.assertEqual(winner['bytes'], len(packet))
        self.assertEqual(winner['codec'], 'zlib')
        self.assertEqual(zlib.decompress(packet[1:]), raw)

    def test_sqlite_scope_and_legacy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'atlas.db'
            db = sqlite3.connect(path)
            db.execute('CREATE TABLE runs(registry,seed,root,layers)')
            payload = zlib.compress(json.dumps([self.context, self.layers]).encode())
            db.execute('INSERT INTO runs VALUES(?,?,?,?)', ('reg', 7, 'root', payload))
            db.commit()
            self.assertEqual(read_run(path, 'reg', 7)['saved_bytes'], 29)
            db.execute('CREATE TABLE numerical_models(registry,seed,origin,receipt)')
            for registry, seed, origin in [('other', 7, 'smith'), ('reg', 6, 'smith'),
                                           ('reg', 7, 'terminal')]:
                db.execute('INSERT INTO numerical_models VALUES(?,?,?,?)',
                           (registry, seed, origin, json.dumps(self.receipt)))
            db.commit()
            self.assertEqual(read_run(path, 'reg', 7)['saved_bytes'], 29)
            db.execute("INSERT INTO numerical_models VALUES('reg',7,'smith',?)",
                       (json.dumps(self.receipt),))
            db.commit()
            db.close()
            self.assertEqual(read_run(path, 'reg', 7)['saved_bytes'], 35)
