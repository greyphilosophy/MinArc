import json
import unittest
import fork_search as fs

class ForkTests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((fs.HERE/'fork.json').read_text())

    def test_minimum(self):
        self.assertEqual(fs.audit(self.d),571670)

    def test_dialog_permutation(self):
        entries=self.d['profile']['resources']
        self.assertEqual([entries[i]['kind'] for i in (27,47)],['DLOG','DITL'])
        entries[27],entries[47]=entries[47],entries[27]
        with self.assertRaises(ValueError):fs.audit(self.d)

    def test_stream_hash(self):
        self.d['streams'].reverse()
        with self.assertRaises(ValueError):fs.audit(self.d)

    def test_no_missing_trial(self):
        self.d['linked'].pop()
        with self.assertRaises(ValueError):fs.audit(self.d)

    def test_loader_is_charged(self):
        self.d['linked'][3]['loader']=0
        with self.assertRaises(ValueError):fs.audit(self.d)

    def test_replay(self):
        self.d['replay'][1]['sha']='stale'
        with self.assertRaises(ValueError):fs.audit(self.d)
