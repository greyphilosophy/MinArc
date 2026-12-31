import tempfile
from pathlib import Path
import unittest

from discover import GRID, build, encode, flags


class Graph(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(set(GRID)),24)
        self.assertEqual(len(set(tuple(flags(k)) for k in GRID)),24)

    def test_native(self):
        data=bytes(range(256))*32 + b'word match'*1000
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for key in (GRID[0], GRID[11], GRID[-1]):
                defs=flags(key)
                blob,row=build(folder,data,data,9,False,definitions=defs)
                packet=encode(folder,data,defs+['-DTRACE'])
                self.assertEqual(packet,(folder/'packet').read_bytes())
                self.assertEqual((folder/'trace').stat().st_size,16*len(data))
                self.assertEqual(len(blob),row['overhead']+len(packet))


if __name__=='__main__':
    unittest.main()
