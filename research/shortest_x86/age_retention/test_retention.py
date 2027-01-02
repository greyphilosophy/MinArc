import unittest

from .audit import audit, read, validate
from .model import render


class RetentionTest(unittest.TestCase):
    def test_committed(self):
        audit()

    def test_tamper(self):
        for index, field, value in [(36, 'packed', 0), (1, 'sha', '0'*64),
                                    (36, 'columns', False), (34, 'forecast', '0'*64)]:
            rows = read('layouts.json')
            rows[index][field] = value
            with self.assertRaises(ValueError):
                validate(rows, read('native.json'))
        with self.assertRaises(ValueError):
            validate(read('layouts.json')[:-1], read('native.json'))
        for field, value in [('exact', False), ('sha', '0'*64), ('size', 0)]:
            receipt = read('native.json')
            receipt[field] = value
            with self.assertRaises(ValueError):
                validate(read('layouts.json'), receipt)

    def test_generator(self):
        original, trie = render('base')
        signed, other = render('signed')
        self.assertEqual(trie, other)
        self.assertEqual(signed, original.replace(
            'probWord[alt]<probWord[id]',
            'probWord[alt]/int(wordClock-vocab[alt].stamp)<'
            'probWord[id]/int(wordClock-vocab[id].stamp)'))
        self.assertLess(signed.index('++wordClock;'), signed.index('probWord[alt]/int('))
