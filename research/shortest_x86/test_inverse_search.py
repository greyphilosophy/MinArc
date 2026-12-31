import itertools
import unittest

import inverse_search as inverse
import search


class Inverse(unittest.TestCase):
    def test_exhaustive(self):
        # Independent enumerator and interpreter from tiny64-v1.
        optimum = {}
        for size in range(1, 6):
            for code in search.layer(size):
                # Exclude LOOP only at instruction boundaries, never inside MOV.
                i = 0
                while i < size-1 and code[i] != 0xe2:
                    i += 1 if code[i] == 0xaa else 2
                if i != size-1:
                    continue
                for n in range(5):
                    value = search.replay(code, n, size)
                    if value is not None:
                        optimum.setdefault(value, size)
        for value, size in optimum.items():
            self.assertEqual(inverse.solve(value)['min_bytes'], size)
        for n in range(5):
            for seq in itertools.product((0, 1, 255), repeat=n):
                value = bytes(seq)
                self.assertEqual(inverse.solve(value, byte_limit=5)['reachable'],
                                 value in optimum)

    def test_meet(self):
        a = inverse.demo()
        row = a['witness']
        self.assertFalse(a['excluded']['reachable'])
        self.assertGreater(row['merged'], 0)
        target = bytes.fromhex(a['target'])
        self.assertEqual(search.replay(bytes.fromhex(row['hex']), len(target),
                                       row['min_steps']), target)
        self.assertFalse(inverse.solve(target, step_limit=row['min_steps']-1)['reachable'])
        self.assertTrue(inverse.solve(target, row['min_bytes'], row['min_steps'])['reachable'])

    def test_preimage(self):
        edges = list(inverse.edges(b'X', (0, 88), True))
        self.assertEqual({al for (_, al), op in edges if op == search.MOV[88]}, set(range(256)))
        self.assertIn(((0, 255), search.INC), inverse.edges(b'', (0, 0), True))
        self.assertIn(((0, 0), search.DEC), inverse.edges(b'', (0, 255), True))

    def test_empty(self):
        self.assertEqual(inverse.solve(b'')['hex'], 'c3')
        self.assertFalse(inverse.solve(b'', 0)['reachable'])
        with self.assertRaises(ValueError):
            inverse.solve(b'', step_limit=-1)
