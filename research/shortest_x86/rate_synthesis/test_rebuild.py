"""Optional native relink test using the pinned archive and its arithmetic streams."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from certificate import D, load, model
from experiment import records
import link
from verify_record import ARCHIVE

PACKAGE = os.environ.get("MINARC_RATE_ARCHIVE")


@unittest.skipUnless(PACKAGE, "set MINARC_RATE_ARCHIVE to the original experiment ZIP")
class RebuildTests(unittest.TestCase):
    def test_archived_executables(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            with Path(PACKAGE).open("rb") as package:
                self.assertEqual(link.sha(package.read()), ARCHIVE)
                package.seek(0)
                with ZipFile(package) as archive:
                    archive.extractall(root)
            with patch.object(link, "SRC", root / "src"), patch.object(link, "REF", root / "ref"):
                for row in records(load, D):
                    name = row["plan"]["name"]
                    with self.subTest(candidate=name):
                        self.compare_build(root / "out" / name, root / "rebuilt" / name, row)

    def compare_build(self, original, rebuilt, row):
        inner = (original / "inner").read_bytes()
        start = row["front"] + link.PREFIX_BYTES
        stream = inner[start:start + row["main"]]
        self.assertEqual(link.sha(stream), row["stream"])
        expert, decoder = model(row["plan"])
        result = link.build(rebuilt, expert, decoder, stream, newer=True)
        for key, value in result.items():
            self.assertEqual(value, row[key], key)
        for name in ("decoder.cpp", "expert.h", "inner", "winner.run"):
            self.assertTrue((rebuilt / name).read_bytes() == (original / name).read_bytes(), name)
