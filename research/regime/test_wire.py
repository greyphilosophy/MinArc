"""Exercise the actual training, serialization and decoder on a small distribution shift."""

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest


class Wire(unittest.TestCase):
    def test_change(self):
        src = Path(__file__).resolve().parent
        with TemporaryDirectory() as folder:
            work = Path(folder)
            raw = work / "source"
            raw.write_bytes((b"ab" * 4096 + b"ac" * 4096) * 4)

            def run(*args):
                return subprocess.check_output(args, cwd=work, text=True)

            for name in ("discover", "wire", "compare", "overlap"):
                run(
                    "g++",
                    "-std=c++17",
                    "-O2",
                    "-ffp-contract=off",
                    src / (name + ".cpp"),
                    "-o",
                    name,
                )
            run("./overlap", "--test")
            trials = run("./discover", raw).splitlines()
            chosen = (work / "policy").read_text().split()
            self.assertEqual(
                chosen, min((t.split() for t in trials), key=lambda t: float(t[5]))[:5]
            )
            size, length, triggers = map(
                int, run("./wire", "policy", raw, "packet").split()
            )
            packet = (work / "packet").read_bytes()
            self.assertEqual(size, len(raw.read_bytes()))
            self.assertEqual(length, len(packet))
            self.assertEqual(packet[:5], size.to_bytes(4, "little") + b"\x02")
            learned = run("./compare", "policy", raw).splitlines()[-1].split()
            self.assertEqual(learned[0], "learned")
            self.assertEqual(int(learned[4]) + 4, length)
            self.assertEqual(int(learned[3]), triggers)
