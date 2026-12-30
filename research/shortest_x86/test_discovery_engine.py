"""The search receipt is data. A modified price must invalidate its certificate."""
from pathlib import Path
import copy
import json
import unittest
from unittest.mock import patch
from discovery_engine import replay,bounded
from discovery_check import check, costs, menu, HERE, certificate
from emulated_loader import unpack
from predictor_grid import header
from window_bound import ledger


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((HERE/'round18.json').read_text())

    def test_full_price(self):
        rows,winner,prior,widths=menu(self.data)
        self.assertEqual(check(self.data),winner)
        self.assertEqual(winner['total'],572972)
        self.assertEqual(prior['cost']['stored']-winner['total'],10)
        self.assertEqual(len(widths)*(len(rows)+1),46080)
        self.assertEqual(sum(1 for w in widths if w==min(widths)),2)
        self.assertEqual(costs(self.data),self.data['costs'])
        self.assertIn('theorem minimum',certificate(self.data))

    def test_bad_data(self):
        for path,value in [
            (['full','rows',1,'key'],[1,0]),
            (['joint','screens',1,'rows',1,'screened'],0),
            (['prices','rows',3,'total'],0),
            (['joint','rows',4,'z3','obligations','packet-pointer'],'unknown'),
            (['widths','reassembled'],43199),
            (['raw','elf','remaining'],'excluded'),
            (['emulation','inner'],''),
            (['arithmetic','previous_excluded','four_byte_misses'],0),
            (['windows','bound','through_fuel'],140288),
            (['native','combo11','bytes'],3141621),
        ]:
            with self.subTest(path=path):
                data=copy.deepcopy(self.data)
                q=data
                for key in path[:-1]:q=q[key]
                q[path[-1]]=value
                with self.assertRaises(ValueError):check(data)

    def test_unknown_binary(self):
        with patch('subprocess.check_output') as child:
            with self.assertRaises(ValueError):replay(b'\xc3',Path('/'))
            child.assert_not_called()
        with self.assertRaises(ValueError):unpack(b'\x7fELF')

    def test_calibration_input(self):
        self.assertIn('confidence=lg+16*(file>=10)',header(3,0))
        self.assertIn('k=1;k<14;k++',header(3,0))
        self.assertIn('features[0]=base*0.5f;',header(0,1))
        self.assertIn('features[0]=(guess?1.f:-1.f);',header(2,2))

    def test_ledger(self):
        rows=self.data['windows']['counts']
        self.assertEqual([ledger(rows,572971,w) for w in [8,16,32,64]],
                         self.data['windows']['memory'])
        self.assertEqual(ledger(rows,572971,64,3141622)['necessary_events'],0)

    def test_bounded_search(self):
        counts=self.data['windows']['counts']
        from window_bound import exclusions
        with patch('window_bound.demo',return_value={'counts':counts,'bound':exclusions(counts,572971)}), \
             patch('fallthrough._enumerate') as search:
            result=bounded(bytes(3141622),572971,140287,1)
            self.assertTrue(result['excluded_through_bound'])
            self.assertEqual(result['lower'],572976)
            search.assert_not_called()
            search.return_value=dict(lower=572966,upper=None)
            result=bounded(bytes(3141622),572971,140288,0)
            self.assertEqual(search.call_args.args[-1],572966)
