import unittest
from . import generated_hubs as g
from optimization import steiner as s


class Generation(unittest.TestCase):
    def test_parents_first(self):
        blocks = [b'a'*128,b'b'*128,b'c'*128,b'd'*128]
        mask = 7
        seed = s.HEADER.pack(8,mask,0)
        roots = [s.record(i,255,s.edge(b)) for i,b in enumerate(blocks)]
        expected = b'c'*128
        with self.assertRaises(ValueError):
            g.decode(seed+b''.join(roots),512)
        result,hub = g.decode(b''.join(roots[:3])+seed+roots[3],512)
        self.assertEqual(result,b''.join(blocks))
        self.assertEqual(hub,expected)

    def test_cycle(self):
        # The tempting cheap link to source 0 would create a cycle.
        roots = [s.record(i,255,bytes(20)) for i in range(4)]
        links = [s.record(i,8,b'x') for i in range(4)]
        wire = g.schedule(4,roots,links,[7])
        self.assertEqual(len(wire),3*24+4+5)
        self.assertEqual(wire[-5:],links[3])

    def test_identities(self):
        for a in (0,1):
            for b in (0,1):
                for c in (0,1):
                    self.assertEqual(g.majority(bytes([a]),bytes([b]),bytes([c])),
                                     bytes([int(a+b+c>=2)]))

    def test_early(self):
        a,b = b'a'*128,b'b'*128
        seed = s.record(8,3,s.edge(b'\0'*128))
        roots = s.record(0,255,s.edge(a))+s.record(1,255,s.edge(b))
        child = s.record(2,8,b'\0')
        value = s._xor(a,b)
        self.assertEqual(g.decode(roots+seed+child,384),(a+b+value,value))
        with self.assertRaises(ValueError):
            g.decode(roots+child+seed,384)
