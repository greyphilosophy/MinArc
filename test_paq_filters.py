import base64
import random
import unittest

from optimization import paq_filters as filters


class Filters(unittest.TestCase):
    def test_reversible(self):
        noise = random.Random(6).randbytes(12345)
        cases = [b'line\r\n'*128, base64.b64encode(noise), base64.b85encode(noise),
                 base64.a85encode(noise), b'MZ'+noise, b'RIFF0000WAVE'+noise,
                 b'\x7fELF'+(b'\xe8\xe9\0\0\0'*250)]
        seen = set()
        for data in cases:
            for packet in filters.offers(data):
                seen.add(packet[4])
                self.assertEqual(filters.restore(packet, len(data)), data)
                for bad in (packet[:-1], packet+b'x', packet[:4]+b'\xff'+packet[5:]):
                    with self.assertRaises(ValueError):
                        filters.restore(bad, len(data))
                with self.assertRaises(ValueError):
                    filters.restore(packet, len(data)-1)
        self.assertEqual(seen, set(range(8)))

    def test_minarc_filter_dispatch(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import minarc

        raw = base64.b64encode(random.Random(99).randbytes(6000))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src, packed, dst = root/'src', root/'packed', root/'dst'
            src.write_bytes(raw)
            # Isolate the real filter competition from the slow global fit.
            with patch.object(minarc, 'member', return_value=b'\0'+raw):
                minarc.pack(src, packed, root, minarc.MIB, (), paq=True)
            offset = minarc.HEADER.size + minarc.FRAME.size
            self.assertEqual(packed.read_bytes()[offset:offset+4], b'OCF1')
            minarc.recover(packed, dst, root, ())
            self.assertEqual(dst.read_bytes(), raw)
