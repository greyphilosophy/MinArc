import json
import unittest
from pathlib import Path
from . import regional as r


class Tests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads(Path(__file__).with_name('regional-calgary.json').read_text())
        self.rows=self.report['rows']

    def test_prices_and_certificate(self):
        self.assertEqual(self.report['length'],3141622)
        self.assertEqual(self.report['input_sha256'],
            '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        self.assertEqual(self.report['selected'],min(range(len(self.rows)),
                         key=lambda i:self.rows[i]['total']))
        for row in self.rows:
            self.assertGreater(row['decode'],0)
            self.assertEqual(row['switch'],self.rows[0]['switch'])
            self.assertEqual(len(row['sha256']),64)
        r.d.lean(r.proof(self.rows))

    def test_local_activity(self):
        self.assertNotIn('alarms',self.rows[0])
        for row in self.rows[1:]:
            self.assertEqual(len(row['alarms']),32)
            self.assertTrue(all(0<=n<=1+3141622//4097 for n in row['alarms']))
        self.assertGreater(len(set(self.rows[1]['alarms'])),1)

    def test_reject_incomplete_or_undercharged(self):
        with self.assertRaises(ValueError):
            r.proof(self.rows[:-1])
        self.rows[0]['reader']-=1
        with self.assertRaises(ValueError):
            r.proof(self.rows)


class InputTests(unittest.TestCase):
    def test_unreachable_threshold(self):
        with self.assertRaises(ValueError):
            r.build(b"test",[4,450,1024,4096])

    def test_short_input(self):
        with self.assertRaises(ValueError):
            r.search(b'abc')
