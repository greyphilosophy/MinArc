import unittest
from .model import canonical, layouts, profile, render
from .proof import audit, read, validate


class DiscoveryTests(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(len(list(layouts())), 36)
        self.assertEqual(len(canonical()), 15)
        for w,h,g,_ in layouts():
            self.assertEqual(profile(w,h,g), profile(w,g,g))
        self.assertEqual(len({render(k)[0] for k in canonical()}), 15)

    def test_connections(self):
        src = render((256,4,True))[0]
        self.assertIn('(state.v[i]+state.v[i+64]+state.v[i+128]+state.v[i+192])*0.25f',src)
        self.assertEqual(profile(256,4,4), (12,)*64+(14,)*64+(10,)*64+(15,)*64)
        with self.assertRaises(ValueError):
            render((64,1,True))

    def test_incomplete(self):
        rows = read()['models']
        rows[-1]['rows'].pop()
        with self.assertRaises(ValueError):
            validate(rows)

    def test_missing_cost(self):
        rows = read()['models']
        rows[2]['rows'][0]['total'] -= 1
        with self.assertRaises(ValueError):
            validate(rows)

    def test_wrong_source(self):
        rows = read()['models']
        rows[1]['sources'] = rows[0]['sources']
        with self.assertRaises(ValueError):
            validate(rows)

    def test_short_trace(self):
        rows = read()['models']
        rows[0]['groups'][1]['coded'] -= 1
        with self.assertRaises(ValueError):
            validate(rows)

    def test_missing_recovery(self):
        data = read()
        data['challenger']['exact'] = False
        with self.assertRaises(ValueError):
            audit(data)
