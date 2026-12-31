"""Compatibility checks using independently framed archives."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import minarc as arc


class ArchiveDispatch(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def recover(self, magic, packet, expected=b"abcd", chunk=arc.MIB):
        source = self.root / "archive"
        output = self.root / "output"
        header = arc.HEADER.pack(magic, len(expected), chunk, hashlib.sha256(expected).digest())
        frame = arc.FRAME.pack(len(expected), len(packet), hashlib.sha256(packet).digest())
        source.write_bytes(header + frame + packet)
        self.assertEqual(arc.recover(source, output, self.root, ()), magic.decode())
        self.assertEqual(output.read_bytes(), expected)

    def test_member_versions(self):
        versions = [f"MNA{i}".encode() for i in range(1, 10)] + [b"MNS1", b"MNAA"]
        for tag, module, first in [
            (b"T", "template_codec", 2),
            (b"G", "optimization.graph_codec", 6),
            (b"V", "optimization.transforms", 7),
            (b"A", "optimization.splice", 8),
            (b"Y", "optimization.targets", 9),
            (b"S", "optimization.sets", 10),
        ]:
            for index, magic in enumerate(versions, 1):
                with self.subTest(tag=tag, magic=magic), patch(module + ".decode", return_value=b"abcd") as decode, patch("minarc.Bank"):
                    if index < first:
                        with self.assertRaisesRegex(ValueError, "invalid model header"):
                            self.recover(magic, tag + b"\0")
                        decode.assert_not_called()
                    else:
                        self.recover(magic, tag + b"\0")
                        decode.assert_called_once()

    def test_special_formats(self):
        self.recover(b"MNA2", b"Rx", b"xxxx", 1024 * arc.MIB)
        self.recover(b"MNP1", b"\0abcd", chunk=4)
        with patch("optimization.layout.recover", return_value=b"abcd") as layout:
            self.recover(b"MNX1", b"Rx")
            layout.assert_called_once()

    def test_bank_flag(self):
        with self.assertRaisesRegex(ValueError, "missing bank flag"):
            self.recover(b"MNS1", b"\x80")
        with patch("minarc.Bank") as bank:
            reader = bank.return_value.__enter__.return_value
            reader.decode.return_value = b"abcd"
            self.recover(b"MNA6", b"\x80", chunk=arc.MIB | arc.BANK_FLAG)
            reader.decode.assert_called_once_with(b"\x80", 4)

    def test_outcome_versions(self):
        expected = bytes(32)
        for signature, first in [(b"OCM4", 4), (b"OC5A", 4), (b"OCSW", 5)]:
            packet = signature + len(expected).to_bytes(4, "little") + bytes(23)
            with self.subTest(signature=signature), patch("minarc.Bank"), \
                    patch("minarc.read_outcome", return_value=expected) as read, \
                    patch("minarc.uncode", side_effect=ValueError("legacy decoder")):
                with self.assertRaisesRegex(ValueError, "legacy decoder"):
                    self.recover(f"MNA{first - 1}".encode(), packet, expected)
                self.recover(f"MNA{first}".encode(), packet, expected)
                read.assert_called_once_with(packet, self.root)

    def test_encoder_keeps_newest_revision_in_either_order(self):
        source = self.root / "input"
        source.write_bytes(bytes(2 * arc.MIB))
        output = self.root / "archive"
        packets = [b"OCM4", b"OC5A", b"OCSW"]
        for winners, revision in [((0, 1), b"MNA4"), ((2, 0), b"MNA5"), ((1, 2), b"MNA5")]:
            options = [tuple(p if i == winner else p + b"x" for i, p in enumerate(packets))
                       for winner in winners]
            with self.subTest(winners=winners), patch("minarc.Bank") as bank, \
                    patch("minarc.member", return_value=b"original"), \
                    patch("template_codec.choose", return_value=b"original"), \
                    patch("minarc.outcomes", side_effect=options):
                bank.return_value.__enter__.return_value.encode.return_value = (b"longer", [])
                arc.pack(source, output, self.root, arc.MIB, (), use_bank=True)
                archive = output.read_bytes()
                self.assertEqual(archive[:4], revision)
                self.assertEqual(archive[arc.HEADER.size + arc.FRAME.size:][:4], packets[winners[0]])
                self.assertEqual(archive[-4:], packets[winners[1]])
