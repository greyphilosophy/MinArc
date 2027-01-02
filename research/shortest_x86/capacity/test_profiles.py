import json
from pathlib import Path
import unittest

from . import profiles as p


class ProfileTests(unittest.TestCase):
    def test_report(self):
        here=Path(__file__).parent
        r=json.loads((here/'profiles-book1.json').read_text())
        self.assertEqual(len(r['files']),14)
        self.assertEqual(sum(r['section_lengths']),768771)
        for name, table in [('held_out','stream_bytes'),('continuous','carried_bytes')]:
            self.assertEqual(p.evaluate(r['profiles'],r[table]),r[name])
            fake=r[table][:8]+[[0]*len(p.WIDTHS)]*16
            changed=p.evaluate(r['profiles'],fake)
            for rule in ('fixed','same_section','previous_section'):
                self.assertEqual(changed[rule]['first_widths'],r[name][rule]['first_widths'])
        prior=json.loads((here/'width-book1.json').read_text())
        self.assertEqual(prior['sha256'],r['files']['book1']['sha256'])
        for i,w in enumerate(p.WIDTHS):
            self.assertEqual(sum(row[i] for row in r['carried_bytes']),prior['prices'][w-1][1])

    def test_causal(self):
        r=json.loads(Path(__file__).with_name("profiles-book1.json").read_text())
        costs=r["carried_bytes"]
        for i in range(8,24):
            altered=costs[:i]+[[0]*len(p.WIDTHS)]*(24-i)
            result=p.evaluate(r["profiles"],altered)["trailing3"]
            self.assertEqual(result["first_widths"][i-8],r["continuous"]["trailing3"]["first_widths"][i-8])

    def test_constant(self):
        self.assertEqual(p.profile(bytes(512))['byte_entropy'],0)
