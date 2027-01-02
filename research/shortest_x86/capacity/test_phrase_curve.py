import unittest

import numpy as np

from .phrase_curve import synthesize


class PhraseCurveTest(unittest.TestCase):
    def test_overlaps_and_escape(self):
        raw = bytes(range(256)) + b'abcabcabcaaaaaa'*9
        bits = np.full(len(raw), 6.)
        for prices in ([7]*16, [5]*4+[8]*12):
            for data, entries, proxy in synthesize(raw, bits, prices):
                stream = iter(data)
                out = bytearray()
                for b in stream:
                    if b >= 240:
                        out.extend(entries[b-240])
                    else:
                        out.append(next(stream) if b == 239 else b)
                self.assertEqual(bytes(out), raw)
                # Independent forward relaxation of every literal and phrase.
                best = [0]+[10**9]*len(raw)
                for j, b in enumerate(raw):
                    best[j+1] = min(best[j+1], best[j]+6+8*(b >= 239))
                    for price, word in zip(prices, entries):
                        if raw.startswith(word, j):
                            best[j+3] = min(best[j+3], best[j]+price)
                self.assertEqual(best[-1]*256, proxy)
