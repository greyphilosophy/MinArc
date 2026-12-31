import json
import unittest
import shared as s


class SharedTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((s.HERE/'shared.json').read_text())

    def test_grid(self):
        self.assertEqual(len(set(s.MODES)),32)
        self.assertEqual(self.data['sources'],s.sources())
        self.assertEqual(self.data['rows'][0]['sha'],s.BASE)
        self.assertEqual(min(x['total'] for x in self.data['rows']),self.data['certificate']['total'])

    def test_bounds(self):
        for shift in [0,40,41,47,64]:
            with self.assertRaises(ValueError):
                s.source([0,0,0,shift])
            with self.assertRaises(ValueError):
                s.encode(None,None,[0,0,0,shift],None)

    def test_dictionary(self):
        for masks,score in s.path(self.data):
            self.assertEqual(len(masks),32)
            self.assertEqual(s.boot.expand(s.boot.encode(masks)),masks)
            self.assertEqual(len(s.boot.encode(masks)),score[0])

    def test_tamper(self):
        for field in ['code','x86','seismic_and_flush','total']:
            with self.subTest(field=field):
                d=json.loads(json.dumps(self.data))
                d['rows'][2][field]+=1
                with self.assertRaises(ValueError):
                    s.certify(d)

    def test_missing_move(self):
        self.data['screen']['history'][3].pop()
        with self.assertRaises(ValueError):
            list(s.path(self.data))

    def test_missing_trial(self):
        del self.data['rows'][1]
        with self.assertRaises(ValueError):
            s.certify(self.data)

    def test_terminal_mask(self):
        self.data['screen']['masks'][0]^=1
        with self.assertRaises(ValueError):
            list(s.path(self.data))


if __name__=='__main__':
    unittest.main()
