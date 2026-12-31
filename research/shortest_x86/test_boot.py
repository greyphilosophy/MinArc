import unittest

import boot


class Prices(unittest.TestCase):
    def test_portfolio(self):
        self.assertEqual(boot.choose(100, [101, 120]), 0)
        self.assertEqual(boot.choose(100, [98, 89]), 2)
        self.assertEqual(boot.choose(100, [100]), 0)

    def test_masks(self):
        self.assertEqual(boot.expand(boot.encode([0, 255, 65792])), [0, 255, 65792])
        with self.assertRaises(ValueError):
            boot.encode([66])

    def test_reader(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            w = Path(temp)
            front = bytes(range(256))*4 + bytes(128)
            tail = b'fixed arithmetic stream'
            boot.host(w, len(front))
            for masks in (boot.d.seed_masks(), [0]*32):
                coded = boot.compress(w, front, masks)
                result = boot.build(w, front+tail, coded, len(tail),
                                    normalize=False, masks=masks, check_only=True)
                self.assertEqual(result, front+tail)

    def test_screen_path(self):
        import json
        for tamper in (lambda r: r['rows'].pop(),
                       lambda r: r['rows'][1]['masks'].reverse(),
                       lambda r: r['rows'][0].update(digits=1),
                       lambda r: r.update(selected=0)):
            report = json.loads((boot.HERE/'boot.json').read_text())
            boot.verify_path(report)
            tamper(report)
            with self.assertRaises(ValueError):
                boot.verify_path(report)
