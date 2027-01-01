import itertools
import os
from pathlib import Path
import tempfile
import unittest

if __package__:
    from .capacity.test_capacity import TestCapacity
    from .joint_windows.test_windows import JointWindows
    from .six_windows.test_six import SixWindows
    from .compact_routes.test_routes import CompactRoutes
    from .fibonacci.test_fib import TestFib
    from .fib_champion.test_port import FibChampion
    from .proof_search import certificate, check, discover, replay, source
else:
    from proof_search import certificate, check, discover, replay, source


@unittest.skipUnless(__package__, "run from repository root")
class NeuralAbstractSearch(unittest.TestCase):
    def test_complete(self):
        from .abstraction.cli import snapshot
        from .abstraction.proof import validate_book
        report,*_ = snapshot()
        self.assertEqual(len(validate_book(report)),54)
        self.assertEqual(sum(len(x["bands"]) for x in report["readers"]),151)

    def test_reject(self):
        from .abstraction.cli import snapshot
        from .abstraction.proof import validate_book, bands, WIN
        for mutate in (
            lambda d: d["readers"].pop(),
            lambda d: d["readers"][0]["bands"].pop(),
            lambda d: d["readers"][1]["rows"].pop(),
            lambda d: d["readers"][0]["samples"][1].update(weights=0),
            lambda d: d["readers"][0]["reader"].update(header=0),
            lambda d: d["gains"].reverse(),
        ):
            report,*_ = snapshot()
            mutate(report)
            with self.assertRaises(ValueError):
                validate_book(report)
        rows = snapshot()[0]["readers"][0]["rows"]
        self.assertIsNone(bands(rows,0,WIN))
        self.assertEqual(len(bands(rows,WIN,WIN)),6)

    @unittest.skipUnless(os.getenv("PROOF_LEAN"), "set PROOF_LEAN and put lean on PATH")
    def test_minimum(self):
        from .abstraction.cli import snapshot
        from .abstraction.proof import audit
        result = audit(*snapshot())
        self.assertEqual((result["total"],result["floor"]),(569445,569688))


class ProofSearch(unittest.TestCase):
    def test_refinement(self):
        for data, fuel, low, high in [
            (b"", 2, 1, 1), (bytes(10), 64, 4, 4), (b"a"*8, 64, 6, 6),
            (b"\0"+b"y"*8, 64, 6, 6), (b"abcde!", 64, 9, 9),
            (bytes(range(0, 60, 3)), 101, 10, 10),
            (bytes(range(0, 60, 3)), 100, 23, 23),
            (bytes(range(42, 74)), 100, 8, 8),
            (bytes([0, 255, 254, 253, 252]), 64, 6, 6),
            (bytes(8), 10, 4, 9),
            (bytes(range(100)), 301, 6, 6),
            (bytes(range(99))+b"x", 301, 103, 103),
        ]:
            code, r = discover(data, fuel)
            self.assertEqual((r["lower"], r["upper"]), (low, high))
            self.assertEqual(bool(r["open"]), low != high)
            self.assertEqual(replay(code, len(data), fuel), data)
        for f in (5, 2**64):
            with self.assertRaises(ValueError):
                discover(b"abcd", f)

    def test_conjectures(self):
        for stride in (1, 2, -3, 5):
            data = bytes((42 + stride*i) % 256 for i in range(40))
            code, report = discover(data, 400)
            event = report["events"][-1]
            self.assertEqual(event["rule"], "conjecture")
            proposal = event["synthesis"]
            self.assertEqual(proposal["coefficients"], (2, 0, 6))
            self.assertEqual(proposal["guard"], (1, 2))
            self.assertEqual(len(code), 6 + 2*abs(stride))
            self.assertTrue(proposal["counterexamples"])
            for bad in proposal["counterexamples"]:
                j,r,p,b = (bad[k] for k in ("j","r","pre","body"))
                a,d,c = bad["coefficients"]
                self.assertGreater(a*j+d*r+c, p+b+3)
                self.assertGreaterEqual(b, 1+2*j)
                self.assertTrue(p >= 2 or b >= 1+2*r)
        # Same distance, opposite directions.
        _, report = discover(bytes(range(255, 223, -1)), 120)
        self.assertEqual(report["upper"], 6)
        _, report = discover(bytes((255+i)%256 for i in range(32)), 120)
        self.assertFalse(report["open"])
        self.assertEqual(report["lower"], 8)
        self.assertEqual(report["events"][-1]["rule"], "signed")

    def test_extensions(self):
        for step in (-3, -1, 1, 3, 5):
            n = 32
            data = bytes(((i-1)*step)%256 for i in range(n))
            threshold = n*(2+abs(step))+2
            for f in (threshold-1, threshold):
                code,r = discover(data, f)
                self.assertFalse(r["open"])
                self.assertEqual(len(code), n+3 if f < threshold else 6+2*abs(step))
                last = r["events"][-1]
                self.assertEqual(last["rule"], "nonlinear" if f < threshold else "signed")
                if f < threshold:
                    self.assertEqual(last["synthesis"]["required"], threshold)
        # Reflection alone aliases 128 with zero. Large radii must also
        # challenge affine guesses that fit only the small sample grid.
        for start in (128, 236):
            seq = bytes((start+7*i)%256 for i in range(32))
            for f,expected in ((289,35),(290,20)):
                _,r = discover(seq,f)
                self.assertEqual((r["lower"],r["upper"]), (expected,expected))
        _,r = discover(bytes([7])+bytes(range(31)), 100)
        self.assertEqual(r["events"][-1]["rule"], "recurrence")
        self.assertEqual(r["lower"], 35)
        # A reset may break the first triple if the tail is constant.
        _,r = discover(bytes([0])+bytes([9])*31)
        self.assertEqual(r["upper"], 6)
        self.assertNotEqual(r["events"][-1]["rule"], "recurrence")

    def test_short(self):
        for n in range(7):
            for xs in itertools.product([0, 1, 255], repeat=n):
                code, r = discover(bytes(xs))
                self.assertEqual(replay(code, n, r["fuel"]), bytes(xs))
                self.assertLessEqual(r["lower"], len(code))

    @unittest.skipUnless(os.getenv("PROOF_LEAN"), "set PROOF_LEAN to Lean executable")
    def test_generated(self):
        cases = [b"", bytes(2), bytes(7), b"a"*8, b"abcde!", bytes(range(0, 60, 3)),
                 bytes(range(42, 74)), b"%A AAAAA", bytes([0, 255, 254, 253, 252])]
        proofs = ""
        for i, data in enumerate(cases):
            code, report = discover(data, 102)
            proofs += certificate(data, code, report, f"test{i}")
        for i,(z,f) in enumerate([(255,98),(255,97),(7,100)]):
            data = bytes([z])+bytes(range(31))
            code, report = discover(data, f)
            proofs += certificate(data, code, report, f"extra{i}")
        for f in (289,290):
            data = bytes((128+7*i)%256 for i in range(32))
            code, report = discover(data, f)
            proofs += certificate(data, code, report, f"alias{f}")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Example.lean"
            path.write_text(source(proofs))
            check(os.environ["PROOF_LEAN"], path)


if __package__:
    from . import alu_search as alu
else:
    import alu_search as alu


def rotate_xor():
    data = bytearray([0])
    for _ in range(23):
        x = data[-1]
        data.append((((x<<1)|(x>>7))^129)&255)
    return bytes(data)


class ExtendedALU(unittest.TestCase):
    def test_profile(self):
        self.assertEqual(len(alu.OPS),1545)
        self.assertEqual(alu.orbit_cover(), (0,1,2))
        for raw,f in alu.OPS.items():
            self.assertIsNone(replay(raw+alu.STORE+alu.RET,1,2,alu=alu.OPS))
            self.assertEqual(replay(raw+alu.STORE+alu.RET,1,3,alu=alu.OPS),bytes([f(0)]))
        for bad in ("d0d0","d0d8","f6f0","0480e2fd","d0"):
            self.assertIsNone(replay(bytes.fromhex(bad)+alu.RET,1,10,alu=alu.OPS))

    def test_semantic_cuts(self):
        from unittest.mock import patch
        data = bytes([0,1,2,4,8,16])
        with patch.object(alu, 'orbit_cover', side_effect=AssertionError), \
             patch.object(alu, 'OPS', {}):
            code,r = alu.discover(data,24)
            self.assertEqual(code, alu.COPY+data)
            self.assertEqual(r["lower"],9)
            windows = r["events"][0]["windows"]
            self.assertEqual([w["survives"] for w in windows], [1,40])
            self.assertIsNone(alu.orbit_bounds.discover(data[:3]))
            self.assertIsNone(alu.orbit_bounds.discover(data[1:]))
            _,repeat = alu.discover(b"AAABBB",100)
            self.assertEqual(repeat["lower"],9)
        _,r = alu.discover(data,25)
        self.assertEqual(r["lower"],8)
        self.assertTrue(r["open"])

    def test_actual_orbits_survive(self):
        for f in alu.OPS.values():
            for x in (0,1,127,128,255):
                y = f(x)
                self.assertTrue(alu.orbit_bounds.compatible(x,y,f(y)))

    def test_wider_minima(self):
        ramp = bytes(range(0,60,3))
        self.assertEqual(discover(ramp,101)[1]["lower"],10)
        for data,fuel,expected in [
            (ramp,61,6), (bytes(range(42,74)),98,8),
            (bytes(range(42,74)),96,35), (bytes([7,248])*10,62,8),
            (rotate_xor(),97,8), (b"",2,1), (bytes(20),41,4),
        ]:
            code,r = alu.discover(data,fuel)
            self.assertEqual((r["lower"],len(code)),(expected,expected))
            self.assertEqual(replay(code,len(data),fuel,alu=alu.OPS),data)
        self.assertIsNone(replay(alu.discover(ramp,61)[0],20,61))
        self.assertTrue(alu.discover(b"abcxyzdef")[1]["open"])
        _,conflict = alu.discover(b"ABACABAC")
        self.assertEqual(conflict["events"][-1]["rule"],"successor")
        self.assertEqual(conflict["lower"],11)

    @unittest.skipUnless(os.getenv("PROOF_LEAN"), "set PROOF_LEAN to Lean executable")
    def test_wide_proofs(self):
        proofs = ""
        for i,(data,fuel) in enumerate([
            (bytes([0,1,2,4,8,16]),24), (bytes([0,1,2,4,8,16]),25),
            (b"AAABBB",100), (bytes(range(0,60,3)),61), (rotate_xor(),97),
            (bytes(range(42,74)),96), (bytes(5),11), (b"abcxyzdef",60), (b"ABACABAC",60),
        ]):
            code,report = alu.discover(data,fuel)
            proofs += alu.certificate(data,code,report,f"wide{i}")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"Wide.lean"
            path.write_text(alu.source(proofs))
            check(os.environ["PROOF_LEAN"], path)


if __package__:
    from . import state_search as state
else:
    import state_search as state


def state_examples():
    a = d = wide = 0
    nested = bytearray()
    high = bytearray()
    for _ in range(24):
        for _ in range(3):
            a ^= d
            d = (d+1)&255
        nested.append(a)
        wide = ((wide*211+0x6a00)>>8)&255
        high.append(wide)
    return {
        "table": b"ABAC"*10,
        "registers": bytes(i*(i+1)//2 % 256 for i in range(24)),
        "branch": bytes([1,2,3,0])*5,
        "multiply": bytes(3**i % 256 for i in range(24)),
        "divide": bytes([64,32,16,8,4,2,1])+bytes(12),
        "wide": bytes(high),
        "nested": bytes(nested),
    }


class StatefulTests(unittest.TestCase):
    def test_synthesis(self):
        for family,data in state_examples().items():
            with self.subTest(family=family):
                code,r = state.discover(data)
                self.assertEqual(r["family"],family)
                self.assertLess(len(code),len(data)+3)
                self.assertLessEqual(r["lower"],len(code))
                p = next(p for _,p in state.candidates(data) if state.image(p)==code)
                self.assertEqual(state.verify(p,data,r["steps"]),r["timing"])
                self.assertIsNone(state.verify(p,data,r["steps"]-1))
        # Same byte, two futures. The single-AL exclusion is unsound here.
        self.assertIsNone(state.obstruction(b"ABAC"*10))
        self.assertEqual(state.discover(b"ABAC"*10)[1]["table_bytes"],4)

    def test_state_limit(self):
        seq = b"".join(bytes((255,i//256,i%256)) for i in range(257))
        self.assertIsNone(state.obstruction(seq[:-3]))
        code,r = state.discover(seq)
        self.assertEqual(r["lower"],len(seq)+3)
        self.assertEqual(code[3:],seq)
        self.assertEqual(len(r["conflict"]["positions"]),257)
        r["conflict"]["positions"][0] = len(seq)
        with self.assertRaises(ValueError):
            state.certificate(seq,code,r)

    def test_traps_and_flags(self):
        for a,b in ((0,255),(255,0),(128,128)):
            for cond,expected in (("eq",a==b),("ne",a!=b),("below",a<b),("aboveEq",a>=b)):
                got = state.execute((("skip",cond,b,23),),a,0,b"",3)
                self.assertEqual(got,(a,0,1) if expected else (23,0,0))
        for op,d in [(("div",0),0),(("div",7),7),(("lookup",),1)]:
            with self.assertRaises(state.Trap):
                state.execute((op,),1,d,b"x",32)
        self.assertEqual(state.execute((("div",1),),254,2,b"",2),(255,2,0))
        for body in [(("inner",0,()),), (("swap",),)*63,
                     (("inner",2,(("swap",),)*63),)]:
            with self.assertRaises(ValueError):
                state.image(state.Kernel((),body))

    @unittest.skipUnless(os.getenv("PROOF_LEAN"), "set PROOF_LEAN to Lean executable")
    def test_certificates(self):
        examples = list(state_examples().values()) + [bytes(range(256))]
        examples += [b"".join(bytes((255,i//256,i%256)) for i in range(257))]
        proofs = ""
        for i,data in enumerate(examples):
            code,report = state.discover(data)
            proofs += state.certificate(data,code,report,f"kernel{i}")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"State.lean"
            path.write_text(state.source(proofs))
            check(os.environ["PROOF_LEAN"],path)


class StateCutTests(unittest.TestCase):
    def test_unpriced(self):
        data = b'ABAC'*10
        code,r = state.discover(data)
        self.assertEqual(r['family'],'table')
        for tag in ('branch','registers'):
            self.assertIn(tag,r['cuts'])
            self.assertNotIn(tag,r['screened'])
        self.assertEqual(r['cuts']['table']['lower'],20)
        r['cuts']['table']['lower'] += 1
        with self.assertRaises(ValueError):
            state.certificate(data,code,r)

    def test_table_floor(self):
        # Generates a table without pruning. Its mandatory bytes exceed literal.
        data = b'ABCABC'
        self.assertIn('table',dict(state.candidates(data)))
        _,r = state.discover(data)
        self.assertNotIn('table',r['screened'])
        self.assertEqual(r['cuts']['table']['lower'],20)

    def test_matching(self):
        # Compare the matching algorithm against all small three-edge subsets.
        for seq in itertools.product(range(4), repeat=6):
            data = bytes(seq)
            pairs = list(zip(data,data[1:]))
            found = state.state_cuts.independent_edges(data)
            self.assertEqual(bool(found),any(
                len({y for x,y in group}) == len({(y-x)%256 for x,y in group}) == 3
                for group in itertools.combinations(pairs,3)))

    def test_real_transitions(self):
        for cond in state.JCC:
            for step in (1,7,128,255):
                a,d = 252,0
                values = bytearray()
                for _ in range(40):
                    a,d,_ = state.execute((state.alu(4,step),('skip',cond,3,19)),a,d,b'',4)
                    values.append(a)
                self.assertNotIn('branch',state.state_cuts.discover(values))
        for step in (0,1,37,255):
            a,d = 187,231
            values = bytearray()
            for _ in range(40):
                a,d,_ = state.execute((('addAD',),('addD',step)),a,d,b'',2)
                values.append(a)
            self.assertNotIn('registers',state.state_cuts.discover(values))
