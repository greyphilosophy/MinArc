import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import bench as b, worker


class FourHeads(unittest.TestCase):
    def test_generated_kernel(self):
        self.assertEqual(b.generate('incumbent'), b.d.generate('incumbent'))
        with self.assertRaises(ValueError):
            b.generate('unknown')
        for name in b.MENU[1:]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                w = Path(temp)
                src, trie = b.generate(name)
                (w/'adaptive_expert.h').write_text(src)
                (w/'backoff.h').write_text(trie)
                subprocess.run(['g++','-O2','-std=c++17','-ffp-contract=off','-I',w,
                                b.HERE/'test_model.cpp','-o',w/'test'], check=True)
                subprocess.run([w/'test'], check=True)

    def test_failed_recovery_diagnostics(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'fail'
            path.write_bytes(b'#!/bin/sh\nexit 17\n')
            with self.assertRaisesRegex(ValueError, 'exit=17 stdout=0 stderr=0 peak_KiB='):
                b.d.recover(path, b'', b.d.digest(path))

    def test_worker(self):
        with tempfile.TemporaryDirectory() as temp:
            w = Path(temp)
            for name in b.MENU:
                src, trie = worker.portable(name)
                self.assertNotIn('sqrtss', src)
                self.assertIn('__builtin_sqrtf(norm)', src)
                self.assertEqual(trie,b.generate(name)[1])
                b.compile_model(w, name, worker.portable)
            bad = w/'bad'
            bad.write_bytes(b'x')
            with self.assertRaises(ValueError):
                worker.validate(bad, b.d.digest(bad))
            # A sparse file tests same-size corruption without storing a trace.
            with bad.open('ab') as f:
                f.truncate(4*b.d.r.N)
            with self.assertRaises(ValueError):
                worker.validate(bad, '00'*32)

    def test_receipts(self):
        data = json.loads((b.HERE/'prices.json').read_text())
        b.audit(data)
        for path in [('main',), ('layouts',0,'packed'), ('layouts',1,'total'),
                     ('native','exact'), ('native','sha'), ('native','output'),
                     ('groups',0,'coded'), ('forecast',), ('sources',)]:
            with self.subTest(path=path):
                trial = copy.deepcopy(data)
                target = trial['rows'][1]
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = 0
                with self.assertRaises(ValueError):
                    b.audit(trial)
        for key in ('winner','total'):
            trial = copy.deepcopy(data)
            trial[key] = None
            with self.assertRaises(ValueError):
                b.audit(trial)
