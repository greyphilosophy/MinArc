import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import knowledge as k


class Knowledge(unittest.TestCase):
    def test_interaction(self):
        # Both singletons lose but their pair wins.
        gain = [0,-1,-2,4]+[-9]*28
        p = k.pruning(dict(gain=gain))
        self.assertEqual(p['keep'][31],3)
        self.assertEqual(len(p['edges']),80)

    def test_records(self):
        with tempfile.TemporaryDirectory() as folder:
            w = Path(folder)
            db = w/'kb'
            trace = w/'bits'
            trace.write_bytes(bytes([1,16,0,14])*32)
            # Build a tiny two-label sample from the same binary event format.
            import struct
            n = 64
            raw = b''.join(struct.pack('<6h',v,1,-1,0,0,0) for v in [4097,3584]*32)
            (w/f'events{n}').write_bytes(raw)
            stats = [dict(different=[int(i!=j) for j in range(5)]) for i in range(5)]
            report = dict(trace=k.r.digest(trace.read_bytes()),gain=[0]*32,n=n,stats=stats)
            (w/f'evidence{n}.json').write_text(json.dumps(report))
            (w/'student.json').write_text(json.dumps(dict(student=0,models=[{}])))
            key = k.record(w,db,n)['id']
            self.assertEqual(key,k.record(w,db,n)['id'])
            self.assertEqual(len(k.inherit(db)),1)
            self.assertGreater(k.event(db,key,0)['gain_bits']['edits'],0)
            k.recover_trace(db,key,w/'recovered')
            self.assertEqual(trace.read_bytes(),(w/'recovered').read_bytes())
            with sqlite3.connect(db) as con:
                con.execute("UPDATE block SET digest='changed'")
            with self.assertRaises(ValueError):
                k.event(db,key,1)

    def test_certificate(self):
        a = k.receipt(13)
        k.check(a)
        for edit in [lambda x:x['rows'].pop(), lambda x:x['rows'][1].update(main=3),
                     lambda x:x['full']['gain'].__setitem__(3,0),
                     lambda x:x['deployment'].pop(), lambda x:x['verified'].update(output_bytes=0),
                     lambda x:x['distillation'].update(student=-1),lambda x:x['cpu'].update(total=0)]:
            b = copy.deepcopy(a)
            edit(b)
            with self.assertRaises(ValueError):
                k.check(b)
