import json
from pathlib import Path
import tempfile
import unittest

from .relabel import PLAN, SPACE, assignments, residual
from .search import HERE, build, certificate, pack, synthesize


class RelabelTests(unittest.TestCase):
    def test_residual(self):
        data = b'\xff\x00'+bytes(range(256))*4+b'abcabc'*53
        _,model = synthesize(data)
        packed = pack(model)
        choices = list(assignments(model['rows']))
        self.assertEqual(len(choices),len(SPACE))
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            tail = residual(w,model,packed,data)
            self.assertEqual(tail[:2],data[:2])
            for labels in [choices[0],bytes(15-x for x in choices[-1])]:
                r,image = next(build(w,model,packed,PLAN,('-Oz',),labels))
                packet = image[-r['packet']:]
                archive,_ = next(build(w,model,packed,PLAN,('-Oz',),labels,(data,packet+tail)))
                self.assertEqual(archive['packet'],len(packet)+len(tail))

    def test_receipt(self):
        doc = json.loads((HERE/'relabel.json').read_text())
        shared = json.loads((HERE/'shared.json').read_text())
        self.assertEqual(doc['stats']['target'],shared['target'])
        self.assertEqual(doc['generator']['rows'][0]['sha'],shared['winner'])
        self.assertEqual(doc['stats']['bytes'],3141622)
        for g,a in zip(doc['generator']['rows'],doc['archive']['rows'],strict=True):
            self.assertEqual(a['packet'],g['packet']+doc['stats']['residual'])
            self.assertEqual(a['moved'],g['moved'])
        for name in ('generator','archive'):
            ledger = doc[name]
            self.assertEqual(certificate(ledger,SPACE),
                             (HERE/(name.capitalize()+'Minimum.lean')).read_text())
            ledger['rows'].pop()
            with self.assertRaises(ValueError):
                certificate(ledger,SPACE)
