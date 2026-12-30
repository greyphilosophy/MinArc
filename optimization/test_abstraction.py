import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from optimization.abstraction import ROOT, assemble


class AbstractionTests(unittest.TestCase):
    def test_factor(self):
        body, report = assemble({"main": ["dup", "add"]*100})
        self.assertEqual(body, bytes([1, 2, 0, 3, 5, 6, 0, 21, 0, 100, 0, 0, 0]))
        self.assertEqual(report["total"], 49)
        self.assertEqual(assemble({"main": ["dup", "add"]*4})[1]["blocks"], 0)

    def test_reuse(self):
        plan = {"declare": [{"name": "f", "body": ["dup", "add"]}],
                "main": [["call", "f"]]*100}
        self.assertEqual(assemble(plan)[1]["inferred"], 0)
        self.assertEqual(assemble(plan)[0], assemble({"main": ["dup", "add"]*100})[0])

    def test_bad(self):
        recursive = {"name": "f", "body": [["call", "f"]]}
        for plan in [{"main": [["call", "missing"]]}, {"main": [["byte", True]]},
                     {"main": [], "declare": [recursive]}, {"main": ["missing"]},
                     {"main": [], "seed": [-1]}, {"main": [["run", 256, 0]]}]:
            with self.assertRaises(ValueError):
                assemble(plan)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            archive, restored = Path(td)/"program", Path(td)/"restored"
            cli = [sys.executable, str(ROOT/"minarc.py")]
            def run(*args):
                return json.loads(subprocess.check_output(cli + list(args)))
            result = run("abstract", ROOT/"examples/progression.json", archive)
            self.assertEqual(result["abstraction"]["total"], 57)
            self.assertEqual(archive.stat().st_size, 57)
            run("decompress", archive, restored)
            self.assertEqual(restored.read_bytes(), bytes(range(1, 256)) + b"\0" +
                             (bytes(range(1, 256)) + b"\0")*15)
            data = bytearray(archive.read_bytes())
            data[4] ^= 1
            archive.write_bytes(data)
            failed = subprocess.run(cli+["test", archive], capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn(b"checksum failed", failed.stderr)
