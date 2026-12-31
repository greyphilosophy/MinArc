import subprocess
import tempfile
import unittest
from pathlib import Path

import minarc


class ContextTests(unittest.TestCase):
    def test_selection(self):
        for length in (99, 100, 101):
            old = bytes(100)
            new = b'P' * length
            self.assertIs(minarc.paq_choice(old, new), new if length < 100 else old)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src, packet = root/'src', root/'packet'
            for raw in (b'x', bytes(range(256))*40, b'('*300+b')'*300,
                        b'<item a="x">[1,2,3]</item>\n'*310):
                src.write_bytes(raw)
                minarc.run('online', ['paq', src], root, packet)
                data = packet.read_bytes()
                self.assertEqual(data[:4], b'OCP1')
                for reader in ('online', 'joint_read'):
                    self.assertEqual(subprocess.check_output([minarc.CORE/reader,'d',packet]), raw)
                    for bad in (data[:8]+bytes([data[8]^1])+data[9:], data[:-3]):
                        packet.write_bytes(bad)
                        self.assertNotEqual(subprocess.run([minarc.CORE/reader,'d',packet],
                                                           capture_output=True).returncode, 0)
                    packet.write_bytes(data)
