import json
import unittest
from vocabulary_search import evolve, parse, promote, render, validate
from inherit import HERE


class TestVocabulary(unittest.TestCase):
    def test_rebind(self):
        tree = parse('(data[i-7]^data[i-1])', [1, 7])
        self.assertEqual(render(tree, [1, 19]), '(data[i-19]^data[i-1])')

    def test_repeated(self):
        lib = promote([dict(leaders=[(1,'((data[i-1]+data[i-1])^data[i-2])'),
                                     (2,'((data[i-1]+data[i-1])&data[i-2])')])], [1,2])
        self.assertIn(('+',0,0), lib)

    def test_bounds(self):
        for tree in (-1, True, 6, ['*',0,1], ['+',3,9]):
            with self.assertRaises(ValueError):
                validate(tree)

    def test_retention(self):
        old = [['+',1,2]]
        new = ['^',old[0],0]
        report = dict(rows=[dict(bytes=100,plan='parent'),dict(bytes=100,plan='warm')],
                      search=dict(warm=dict(best=[(1,new)])))
        self.assertEqual(evolve(report,old), old)
        report['rows'][1]['bytes'] -= 1
        self.assertEqual(evolve(report,old), [new]+old)

    def test_measured(self):
        d = json.loads((HERE/'inherit.json').read_text())
        prior = json.loads((HERE/'invent.json').read_text())
        self.assertEqual(d['rows'][0]['sha'], prior['winner'])
        self.assertEqual([r['plan'] for r in d['rows']], ['parent','cold','warm','cold_neighbor','warm_neighbor'])
        for row in d['rows']:
            self.assertEqual(row['output'], prior['target'])
            self.assertEqual(row['packet']+row['overhead'], row['bytes'])
        for mode in ['cold','warm']:
            self.assertEqual(d['search'][mode]['scored'],256)
        for _, tree in d['search']['warm']['best']:
            self.assertTrue(any(child in d['library'] for child in tree[1:]))
        best = min(d['rows'],key=lambda r:r['bytes'])
        self.assertEqual((best['sha'],best['bytes']), (d['winner'],d['bytes']))


if __name__ == '__main__':
    unittest.main()
