import importlib.util
import json
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec('iced_x86'), 'needs requirements-x86.txt')
class SemanticLift(unittest.TestCase):
    def test_roundtrip(self):
        import semantic_lift as s
        code = bytes.fromhex('31c0 7402 31db c3')
        x = s.analyze(b'!'+code+b'!', 1, 1+len(code), details=True)
        self.assertEqual(x['instructions'],4)
        self.assertEqual(x['recognized'],4)
        self.assertEqual(x['distinct_forms'],3)
        self.assertEqual(x['unproved'],4)
        self.assertEqual(x['rattle_dispatched'],0)
        rows = json.loads(json.dumps(x))['records']
        self.assertEqual(s.encoding.restore(rows),code)
        self.assertTrue(rows[0]['live_out'] & s.RflagsBits.ZF)
        self.assertEqual(rows[1]['successors'], [0x400005,0x400007])
        self.assertTrue(rows[-1]['barrier'])
        self.assertTrue(rows[0]['writes'])

    def test_loop(self):
        import semantic_lift as s
        # JC falls through to INC then JMP back. Neither defines CF.
        code = bytes.fromhex('7204 ffc0 ebfa 31db c3')
        rows = s.analyze(code,0,len(code),details=True)['records']
        self.assertTrue(rows[1]['live_in'] & s.RflagsBits.CF)
        self.assertFalse(rows[1]['live_in'] & s.RflagsBits.ZF)

    def test_opaque(self):
        import semantic_lift as s
        x = s.analyze(b'\x0f',0,1)
        self.assertEqual((x['unknown'],x['barriers']), (1,1))
        for a,b in [(-1,1),(0,2),(0,0)]:
            self.assertRaises(ValueError,s.analyze,b'x',a,b)

    def test_optional_dispatch(self):
        import semantic_lift as s
        with patch('certified.audit',return_value=1) as audit:
            row = s.analyze(b'\x90',0,1,rattle='lib',lean='lean')
            self.assertEqual(audit.call_args.args[2:],('lean','lib'))
            self.assertEqual(row['rattle_dispatched'],1)
            self.assertEqual(row['unproved'],1)
        with patch('certified.audit',return_value=0):
            self.assertRaises(ValueError,s.analyze,b'\x90',0,1,rattle='lib')
