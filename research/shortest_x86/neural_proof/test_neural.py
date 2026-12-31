import copy
import json
import subprocess
import unittest

from . import audit as a


class TestNeural(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.loads((a.HERE/'results.json').read_text())
        cls.plans=a.jobs()

    def test_complete(self):
        sha,_=a.validate(self.report,self.plans)
        self.assertEqual(sha,json.loads((a.HERE/'native.json').read_text())['sha'])

    def test_missing_model(self):
        data=copy.deepcopy(self.report)
        data['rows'].pop()
        with self.assertRaises(ValueError):
            a.validate(data,self.plans)

    def test_wrong_order(self):
        data=copy.deepcopy(self.report)
        data['rows'][1:3]=reversed(data['rows'][1:3])
        with self.assertRaises(ValueError):
            a.validate(data,self.plans)

    def test_missing_layout(self):
        data=copy.deepcopy(self.report)
        data['rows'][0]['layouts'].pop()
        with self.assertRaises(ValueError):
            a.validate(data,self.plans)

    def test_unpaid_byte(self):
        data=copy.deepcopy(self.report)
        cut=next(l for row in data['rows'] for l in row['layouts'] if l['cut'])
        cut['lower']-=1
        with self.assertRaises(ValueError):
            a.validate(data,self.plans)

    def test_lean_open_region(self):
        data=copy.deepcopy(self.report)
        data['rows'][0]['layouts'][1]['lower']=0
        with self.assertRaises(subprocess.CalledProcessError) as ctx:
            a.lean(a.certificate(data))
        self.assertIn('is false',ctx.exception.stdout)

    def test_unassisted_decoder(self):
        for variant in (True,False):
            src=a.decoder([10,12,4],variant)
            self.assertIn('consult(prefix,file);',src)
            self.assertNotIn('fread(features',src)
