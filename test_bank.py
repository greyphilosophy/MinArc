import random
import unittest

from bank_codec import Bank


class BankTests(unittest.TestCase):
    def test_sync(self):
        rng = random.Random(197)
        blocks = [rng.randbytes(401), b'cat'*64, b'tree'*907, bytes(range(256))*4,
                  b'xx', b'abab'*801, b'abc'*1034, b'cat'*900]
        with Bank() as enc, Bank() as dec:
            for i, data in enumerate(blocks):
                if i == 1:
                    enc.encode(data)
                    dec.observe(data)
                    continue
                packet, sizes = enc.encode(data, force=i if i < 1 else i-1 if i < 7 else None)
                if i == 7:
                    self.assertEqual(len(packet), min(sizes))
                self.assertEqual(dec.decode(packet, len(data)), data)

    def test_history(self):
        d = random.Random(221).randbytes(15000)
        with Bank() as enc, Bank() as dec:
            first, sizes = enc.encode(d)
            second, more = enc.encode(d)
            self.assertLess(min(more), min(sizes))
            self.assertEqual(dec.decode(first, len(d)), d)
            self.assertEqual(dec.decode(second, len(d)), d)

    def test_malformed(self):
        with Bank() as bank:
            packet,_ = bank.encode(b'hello world'*300)
        for bad in (packet[:-1], packet+b'x', bytes([134])+packet[1:]):
            with self.assertRaises(ValueError), Bank() as worker:
                worker.decode(bad,3300)

    def test_cli_mixed(self):
        import minarc
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        # Exercise both old fallback and bank decode paths through the wrapper.
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            src, arc, dst = d/'in', d/'archive', d/'out'
            data = b'Q'*minarc.MIB + b'abcde'*8192
            src.write_bytes(data)
            with patch.object(minarc,'member',side_effect=lambda x,_: b'RQ' if x[0]==81 else b'\0'+x), \
                 patch('template_codec.choose',side_effect=lambda _,prior: prior):
                stats={}
                fmt=minarc.pack(src,arc,d,minarc.MIB,[],use_bank=True,stats=stats)
                self.assertEqual(sum(stats["wins"]),2)
                self.assertEqual(stats["wins"][-1],1)
                self.assertLess(arc.stat().st_size, stats["prior_bytes"])
            self.assertIn(fmt, ('MNA3','MNA4','MNA5'))
            self.assertEqual(arc.read_bytes()[88:90],b'RQ')
            self.assertEqual(minarc.recover(arc,dst,d,[]),fmt)
            self.assertEqual(dst.read_bytes(),data)
