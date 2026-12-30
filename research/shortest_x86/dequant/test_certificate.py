"""Tamper checks on the archived, finite Calgary ledger. No native binaries run."""
from copy import deepcopy
import json
from pathlib import Path
import hashlib
import unittest
from .certify import KEYS, witness
from .search import MAIN, OTHER, TAIL
from .tensor import canonical
from .model import require

ARCHIVE = Path(__file__).parent / 'evidence'


def validate_frozen(d):
    require([tuple(r['key']) for r in d['rows']]==KEYS,'order')
    require(witness(d)==(ARCHIVE/'Calgary.lean').read_text(),'ledger')
    require(d['main']==MAIN and d['other']==OTHER,'fixed costs')
    require(all(r['total']==r['packed']+r['loader']+TAIL for r in d['rows']),'price')
    require(d['winner']==d['rows'][d['selected']]['sha'] and
            d['bytes']==min(r['total'] for r in d['rows']),'winner')
    return canonical(d['proposals'])


class Evidence(unittest.TestCase):
    def test_complete(self):
        data = json.loads((ARCHIVE/'search.json').read_text())
        plans = validate_frozen(data)
        self.assertEqual(len(plans),6)
        self.assertEqual(sum(p['schedules'] for p in plans),168)
        self.assertEqual(len({r['sha'] for r in data['rows']}),126)
        self.assertEqual(data['bytes'],572849)

    def test_bind_proof_sources(self):
        receipt = json.loads((ARCHIVE/'proof.json').read_text())
        for item in receipt['transcript']:
            path = next(p/item['file'] for p in (ARCHIVE,ARCHIVE.parent,ARCHIVE.parents[3])
                        if (p/item['file']).is_file())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),item['sha'])
            self.assertNotIn('sorryAx',item['log'])

    def test_reject(self):
        data = json.loads((ARCHIVE/'search.json').read_text())
        for mutate in (lambda a:a['rows'].pop(),lambda a:a['rows'].reverse(),
                       lambda a:a['rows'][1].update(packed=11111),
                       lambda a:a['rows'][0].update(total=1),
                       lambda a:a.update(main=0),lambda a:a.update(selected=2),
                       lambda a:a['proposals'][2].update(mask=1)):
            d=deepcopy(data)
            mutate(d)
            with self.assertRaises(ValueError):
                validate_frozen(d)
