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

    def test_capacity_and_inheritance(self):
        for rank, model in [(1, 2), (64, 2), (65, 3), (128, 3), (129, 4), (256, 4)]:
            data = bytes(range(rank)) * 512
            profile, plan, measured = neural.synthesize(data)
            self.assertEqual((profile, measured), (model, rank))
            self.assertEqual(max(plan[:256])+1, rank)
        data = b'a'*16384 + b'b'*16384
        _, plan, _ = neural.synthesize(data, [8192, 8192, 16384])
        self.assertEqual(plan[256], 2)
        self.assertEqual(int.from_bytes(plan[257:261], 'little'), 2*8192+1)
        self.assertEqual(int.from_bytes(plan[261:], 'little'), 2*16384)
        self.assertEqual(neural.synthesize(b'a'*8192 + b'\f' + b'b'*8192)[1][256], 1)

    def test_document_replay(self):
        for count in (32, 96, 192):
            data = (bytes(range(count))*1024)[:32768] + b'\xff'*4096
            model, plan, _ = neural.synthesize(data, [16384, 16384, 4096])
            stream = neural.run('encode', model, len(data), plan + data)
            payload = plan + stream
            packet = neural.TAG + bytes([model]) + payload
            self.assertEqual(neural.decode(packet, len(data)), data)
            with tempfile.TemporaryDirectory() as td:
                work = Path(td)
                (work/'payload').write_bytes(payload)
                sfx.tiny(work, len(data), ['-DGENERAL_NEURAL', f'-DPROFILE={model}'])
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
