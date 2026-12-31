import json
from pathlib import Path
import tempfile
import unittest

import carry


class Carry(unittest.TestCase):
    def test_no_promotion(self):
        self.assertEqual(carry.choose(100, [(1, 'conditional'), (2, 'replay')]), 0)
        self.assertEqual(carry.choose(100, [(100, 'carry')]), 0)
        self.assertEqual(carry.choose(100, [(101, 'carry')]), 0)
        self.assertEqual(carry.choose(100, [(1, 'conditional'), (92, 'carry')]), 2)

    def test_identity(self):
        state = carry.identity(b'outer', b'inner', 'files')
        for a,b,c in [(b'other', b'inner', 'files'), (b'outer', b'changed', 'files'),
                      (b'outer', b'inner', 'stdout')]:
            self.assertNotEqual(state, carry.identity(a, b, c))

    def test_untrusted_cache(self):
        binding = carry.identity(b'outer', b'inner', 'files')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'edge'
            cert = carry.serialize(dict(binding=binding, action='conditional'))
            path.write_bytes(cert)
            pin = carry.digest(cert)
            self.assertEqual(carry.lookup(path, pin, binding)['action'], 'conditional')
            self.assertIsNone(carry.lookup(path, None, binding))
            self.assertIsNone(carry.lookup(path, pin, dict(binding, context='changed')))
            path.write_bytes(cert.replace(b'conditional', b'carry'))
            self.assertIsNone(carry.lookup(path, pin, binding))

    def test_native_receipt_scope(self):
        from boot import f
        inner = f.selected(f.receipt(10))['inner']
        binding = dict(carry.identity(b'x', b'y', 'stdout'), inner=inner)
        self.assertTrue(carry.source_evidence(binding))
        for key in ('context','inner','target','manifest','interface'):
            changed = {**binding, key:'different'}
            self.assertIsNone(carry.source_evidence(changed))

    def test_changed_reference_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            w = Path(folder)
            (w/'modified').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                carry.external(w,w/'modified',w/'modified')

    def test_receipt_pins(self):
        receipt = json.loads((carry.HERE/'carry_results.json').read_text())
        for prefix in ('','native_'):
            cold, warm = (receipt[prefix+s] for s in ('fresh','cached'))
            cert = cold['certificate']
            self.assertEqual(cert, warm['certificate'])
            self.assertEqual(cold['pin'], carry.digest(carry.serialize(cert)))
            self.assertFalse(cold['cache_hit'])
            self.assertTrue(warm['cache_hit'])
            self.assertFalse(cert['full_replay'])
            self.assertEqual(cert['action'], 'carry' if prefix else 'conditional')
            self.assertEqual(cert['binding']['verifier'],
                             carry.identity(b'', b'', 'files')['verifier'])
