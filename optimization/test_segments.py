"""Reference checks for independently restarted recurrence records."""
import itertools
import random
import unittest
import zlib

from . import segments as s


def _sequence(n, lag, order):
    x = bytearray(random.Random(555).randbytes(order*lag))
    while len(x) < n:
        v = x[-lag]
        if order == 2:
            v += x[-2*lag]
        if order == 3:
            v += x[-3*lag] - x[-2*lag]
        x.append(v & 255)
    return bytes(x)


class SegmentTests(unittest.TestCase):
    def check_round_trip(self, data):
        packet = s.encode(data)
        self.assertLessEqual(len(packet), len(data) + s.HEADER.size)
        self.assertEqual(s.decode(packet, len(data)), data)
        return packet

    def test_late_discovery_without_hints(self):
        data = bytes(2730) + _sequence(1366, 27, 2)
        packet = self.check_round_trip(data)
        self.assertLess(len(packet), 110)
        self.assertEqual(s.HEADER.unpack_from(packet), (2729, 0, 2))
        self.assertEqual(s.HEADER.unpack_from(packet, 6)[2], 4)
        self.assertEqual(packet[11], 27)

    def test_independent_restarts(self):
        data = _sequence(2048, 27, 2) + _sequence(2048, 33, 2)
        packet = self.check_round_trip(data)
        self.assertEqual(s.HEADER.unpack_from(packet)[0], 2047)
        self.assertLess(len(packet), len(s._record(data, {(2, 27), (2, 33)})))

    def test_direction_and_depth(self):
        for raw, mode in ((_sequence(4096, 27, 3), 5),
                          (_sequence(4096, 27, 2)[::-1], 7)):
            packet = self.check_round_trip(raw)
            self.assertEqual(s.HEADER.unpack_from(packet)[2], mode)
            self.assertEqual(packet[5], 27)

    def test_shift(self):
        raw = random.Random(44).randbytes(1379) + b"abcd" * 620
        old = s._plan(raw, s._cuts(raw))
        self.assertLess(len(self.check_round_trip(raw)), len(old))

    def test_equal_histograms_and_tie(self):
        ramp = bytes(range(256)) * 6
        raw = ramp + ramp[::-1]
        self.assertIn(len(ramp), s._changes(raw))
        old = s._plan(raw, s._cuts(raw))
        self.assertEqual(len(old), len(s._plan(raw, s._changes(raw))))
        self.assertEqual(self.check_round_trip(raw), old)

    def test_legacy_wins(self):
        raw = b"".join(bytes([v])*512 for v in range(4))
        old = s._plan(raw, s._cuts(raw))
        self.assertLess(len(old), len(s._plan(raw, s._changes(raw))))
        self.assertEqual(self.check_round_trip(raw), old)

    def test_all_partitions(self):
        # Independently enumerate each complete partition of the menu and
        # charge all of its record headers, including the unsegmented case.
        for raw in (random.Random(9).randbytes(513), _sequence(512, 7, 2),
                    _sequence(500, 8, 3) + bytes(105) + _sequence(400, 3, 2)):
            menus = [s._cuts(raw)]
            changes = s._changes(raw)
            if len(changes) > 2:
                menus.append(changes)
            expected = min(self.enumerate_menu(raw, cuts) for cuts in menus)
            self.assertEqual(len(self.check_round_trip(raw)), expected)

    def enumerate_menu(self, raw, cuts):
        cells = [s._probe(raw[i:j]) for i, j in zip(cuts, cuts[1:])]
        weights = {}
        for i, j in itertools.combinations(range(len(cuts)), 2):
            menu = set.union(*cells[i:j])
            if i == 0 and j == len(cells):
                menu.update(s._probe(raw))
            weights[i,j] = len(s._record(raw[cuts[i]:cuts[j]], menu))
        best = len(raw) + 5
        for mask in range(1 << (len(cuts)-2)):
            path = [0] + [i+1 for i in range(len(cuts)-2) if mask >> i & 1]
            path.append(len(cuts)-1)
            best = min(best, sum(weights[i,j] for i, j in zip(path, path[1:])))
        return best

    def test_lanes_and_modes(self):
        for order, lag in itertools.product((1,2,3), (1,27,255)):
            for raw in (random.Random(777).randbytes(1600), b"\xff\x00"*800):
                diff = s._residual(raw, order, lag)
                self.assertEqual(diff[:order*lag], raw[:order*lag])
                self.assertEqual(s._restore(diff, order, lag), raw)
            raw = _sequence(2048, lag, order)
            body = bytes([lag]) + zlib.compress(s._residual(raw, order, lag), 6, -15)
            for direction in (0,3):
                mode = 2 + direction + order
                packet = s.HEADER.pack(len(raw)-1, len(body)-1, mode) + body
                expected = raw[::-1] if direction else raw
                self.assertEqual(s.decode(packet, len(raw)), expected)

    def test_boundaries(self):
        for n in (1, 2, 7, 8, 31, 32, 255, 256, 65536):
            self.check_round_trip(random.Random(908).randbytes(n))
            self.check_round_trip(bytes(n))
        for n in (0, 65537):
            with self.assertRaises(ValueError):
                s.encode(bytes(n))
            with self.assertRaises(ValueError):
                s.decode(b"", n)

    def test_corruption(self):
        data = _sequence(512, 19, 2)
        packet = s.encode(data)
        for i in range(len(packet)):
            with self.assertRaises(ValueError):
                s.decode(packet[:i], 512)
        with self.assertRaises(ValueError):
            s.decode(packet + b"x", 512)
        good = zlib.compress(bytes(512), 6, -15)
        for mode, body in ((9, b"x"), (0, b"x"), (2, b"xx"),
                           (1, good + b"x"), (1, good[:-1]), (1, b"\xff"),
                           (1, zlib.compress(bytes(10000), 6, -15)),
                           (4, b"\x00" + good), (5, b"\xff" + good)):
            frame = s.HEADER.pack(511, len(body)-1, mode) + body
            with self.assertRaises(ValueError):
                s.decode(frame, 512)


class DiscoveryTests(unittest.TestCase):
    def test_nested_transition(self):
        raw = (random.Random(9).randbytes(1200) + bytes(600) + b"abc"*800
               + bytes([255])*900 + random.Random(8).randbytes(700))
        packet = s._recursive(raw, 2)
        self.assertLess(len(packet), len(s._recursive(raw, 1)))
        self.assertEqual(s.decode(packet, len(raw)), raw)

    def test_distant_reuse(self):
        rng = random.Random(2026)
        chunks = [rng.randbytes(4096) for _ in range(8)]
        raw = b"".join(chunks * 2)
        packet = s.discover(raw)
        self.assertLess(len(packet), len(s.encode(raw)))
        self.assertEqual(s.decode(packet, len(raw)), raw)

    def test_group_schedule(self):
        raw = b"abcd"*1024 + b"tail!"
        packet = s._group(raw)
        self.assertEqual(s.decode(packet, len(raw)), raw)
        i = s.HEADER.size
        for bad in (packet[:i]+bytes(8)+packet[i+8:], packet[:-1]):
            with self.assertRaises(ValueError):
                s.decode(bad, len(raw))

    def test_portfolio(self):
        for raw in (b"0", bytes(1024), random.Random(5).randbytes(1537),
                    bytes(777) + b"abc"*500 + bytes(888)):
            packet = s.discover(raw)
            self.assertLessEqual(len(packet), len(s.encode(raw)))
            self.assertEqual(s.decode(packet, len(raw)), raw)



class PredictorTests(unittest.TestCase):
    def test_signatures(self):
        ramp = bytes(range(256))*4
        zig = bytes([0, 1])*512
        self.assertNotEqual(s._signature(ramp), s._signature(zig))

    def test_schedules(self):
        raw = random.Random(10).randbytes(4099)
        for schedule, reordered in s.arrangements(raw, True):
            self.assertEqual(s._ungroup(schedule+zlib.compress(reordered, 6, -15),
                                        len(raw)), raw)
        self.assertTrue(list(s.arrangements(raw, True)))


if __name__ == "__main__":
    unittest.main()
