import hashlib
import random
import tempfile
import unittest
from pathlib import Path

import minarc
from optimization import general_neural as neural, sfx


class NeuralTests(unittest.TestCase):
    def test_routes(self):
        self.assertFalse(neural.eligible(32767))
        self.assertTrue(neural.eligible(32768))
        self.assertTrue(neural.eligible(1 << 26))
        self.assertFalse(neural.eligible((1 << 26) + 1))
        for packet in (b'', neural.TAG + b'\xff1234', neural.TAG + bytes(5)):
            with self.assertRaises(ValueError):
                neural.decode(packet, 32768)

    def test_members_and_images(self):
        data = random.Random(71).randbytes(4096) * 9 + b'odd'
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            for i, name, payload in neural.offers(data):
                packet = neural.TAG + bytes([i]) + payload
                with self.subTest(name=name):
                    self.assertEqual(minarc.decode_member(packet, len(data), len(data),
                                     b'MNAD', minarc.MEMBERS[b'MNAD'], work), data)
                    with self.assertRaises(ValueError):
                        neural.decode(packet[:-1], len(data))
                    with self.assertRaises(ValueError):
                        neural.decode(packet+b'x', len(data))
                    (work/'payload').write_bytes(payload)
                    sfx.tiny(work, len(data), ['-DGENERAL_NEURAL', f'-DPROFILE={i}'])
                    (work/'payload').unlink()
                    self.assertEqual(sfx.tool(work, './image', data=b''), data)

    def test_selection(self):
        data = b'one two three four five\n' * 1600
        best, prices = neural.choose(data, data)
        self.assertEqual(len(best), min(prices.values()))
        self.assertEqual(neural.decode(best, len(data)), data)
        self.assertIs(neural.choose(data, best)[0], best)
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            archive, result = work/'archive', work/'result'
            header = minarc.HEADER.pack(b'MNAD', len(data), minarc.MIB,
                                        hashlib.sha256(data).digest())
            frame = minarc.FRAME.pack(len(data), len(best), hashlib.sha256(best).digest())
            archive.write_bytes(header + frame + best)
            self.assertEqual(minarc.recover(archive, result, work, ()), 'MNAD')
            self.assertEqual(result.read_bytes(), data)


if __name__ == '__main__':
    unittest.main()
