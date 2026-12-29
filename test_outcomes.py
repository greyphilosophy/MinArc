import hashlib
import tempfile
import unittest
from pathlib import Path

import minarc


class OutcomeTests(unittest.TestCase):
    def test_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = (bytes(range(256)) + b' a word a word ') * 32
            packets = minarc.outcomes(data, root)
            # Independent mask-8 OCM4 and mask-31 Adaptive5 study encoders.
            self.assertEqual([hashlib.sha256(p).hexdigest() for p in packets], [
                "7ff4c37e9d19cdfe0b17a98e36920b2e7a8ef394186f4a304b522152dc7a0f3c",
                "79e3a083921b1e3df51550f1344d522e930658358df5124a961d3b7b6ddd84a8"])
            for pkt, sig, extra in zip(packets, (b'OCM4', b'OC5A'), (0, 1)):
                self.assertEqual(pkt[:4], sig)
                self.assertEqual(pkt[12:14], bytes((8,7)))
                self.assertEqual(pkt[24], 4)
                # Two instructions share one byte and four bits are padding.
                self.assertEqual(pkt[25] & 15, 0)
                if extra:
                    self.assertEqual(pkt[26], 31)
                self.assertEqual(minarc.read_outcome(pkt,root), data)
                for bad in (pkt[:-1], pkt+b'X', pkt[:25]+bytes([pkt[25]|1])+pkt[26:]):
                    with self.assertRaises(RuntimeError):
                        minarc.read_outcome(bad,root)

    def test_mixed_members(self):
        # A restart-local adaptive packet must seed a later carried packet.
        from bank_codec import Bank
        from hashlib import sha256
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            seed=b'prefix'*500
            packet=minarc.outcomes(seed,root)[1]
            # Use a small test frame to exercise the same multi-member path.
            with Bank() as bank:
                bank.observe(seed)
                tail=seed[:789]
                carried,_=bank.encode(tail,force=3)
            def frame(raw,buf):
                return minarc.FRAME.pack(len(raw),len(buf),sha256(buf).digest())+buf
            src=root/'arc'
            src.write_bytes(minarc.HEADER.pack(b'MNA4',len(seed+tail),len(seed),
                                              sha256(seed+tail).digest())
                            +frame(seed,packet)+frame(tail,carried))
            with patch.object(minarc,'MIB',len(seed)):
                minarc.recover(src,root/'decoded',root,[])
            self.assertEqual((root/'decoded').read_bytes(),seed+tail)

    def test_selection(self):
        from unittest.mock import patch
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
            root = Path(folder)
            src = root/'input'
            src.write_bytes(b'Q'*96)
            stack.enter_context(patch.object(minarc,'member',return_value=b'X'*50))
            stack.enter_context(patch('template_codec.choose',side_effect=lambda _,old: old))
            bank = stack.enter_context(patch.object(minarc,'Bank')).return_value.__enter__.return_value
            bank.encode.return_value=(bytes([128])+bytes(48), (49,51,52,53,54,55))
            for left,right,fmt,idx in [(48,48,'MNA4',6),(48,47,'MNA4',7),
                                       (49,49,'MNA3',0),(55,60,'MNA3',0)]:
                stats={}
                with patch.object(minarc,'outcomes',return_value=(bytes(left),bytes(right))):
                    self.assertEqual(minarc.pack(src,root/'out',root,minarc.MIB,[],
                                                 use_bank=True,stats=stats),fmt)
                self.assertEqual(stats['wins'][idx],1)
                self.assertEqual((root/'out').stat().st_size,88+min(49,left,right))
