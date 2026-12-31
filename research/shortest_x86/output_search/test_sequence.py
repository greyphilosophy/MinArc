import tempfile
import unittest
from pathlib import Path

from sequence_search import GRID, build, definitions, region


def fork():
    body=bytes(range(256))*4
    head=b''.join(x.to_bytes(4,'big') for x in (256,256+len(body),len(body),28))
    return head.ljust(256,b'\0')+body+head+bytes(12)


class Sequences(unittest.TestCase):
    def test_bounds(self):
        data=fork()
        self.assertEqual(region(b'abc'+data+b'xyz'),(3,len(data)))
        for blob in (data[:-1],data[:-28]+bytes(28),data[:16],b'abc'):
            with self.assertRaises(ValueError):
                region(blob)

    def test_native(self):
        data=b'abc'+fork()+b'after'
        with tempfile.TemporaryDirectory() as tmp:
            for plan in GRID:
                with self.subTest(plan=plan):
                    build(Path(tmp),data,data,9,False,definitions=definitions(plan,*region(data)))


if __name__=='__main__':
    unittest.main()
