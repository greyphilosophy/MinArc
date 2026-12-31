import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent


class Switch(unittest.TestCase):
    def test_packets(self):
        prior = json.loads((HERE.parent / "transfer.json").read_text())
        for name in ("policy", "refined", "signedrule"):
            self.assertEqual(
                (HERE / "policies" / name).read_text().split(),
                prior[name]["parameters"],
            )
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in ("blend", "unpack"):
                subprocess.run(
                    [
                        "g++",
                        "-std=c++17",
                        "-O3",
                        "-ffp-contract=off",
                        HERE / (name + ".cpp"),
                        "-o",
                        d / name,
                    ],
                    check=True,
                )
            raw = (b"abcdef" * 4096 + bytes(range(256)) * 80) * 2
            (d / "input").write_bytes(raw)
            subprocess.run(
                [d / "blend", d / "input", "12", d / "packet"], cwd=HERE, check=True
            )
            self.assertEqual(
                (d / "packet").read_bytes()[:6],
                len(raw).to_bytes(4, "little") + bytes([3, 12]),
            )
            (d / "input").unlink()
            subprocess.run([d / "unpack", "packet", "decoded"], cwd=d, check=True)
            self.assertEqual((d / "decoded").read_bytes(), raw)
