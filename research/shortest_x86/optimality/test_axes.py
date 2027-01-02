import unittest
from itertools import product

from .axes import PLANS, SHAPES, effects, width


class IndependentWidths(unittest.TestCase):
    def test_full_prefix_grid(self):
        expected = {(r,v,t) for r in (64,96)
                    for v,t in product((32,64,96), repeat=2) if max(v,t) <= r}
        self.assertEqual(set(PLANS.values()), expected)
        self.assertEqual(len(PLANS), 13)
        self.assertEqual(SHAPES[96,64,64], 'r96')

    def test_input_bounds(self):
        for shape in [(64,96,64),(64,64,96),(64,0,32),(64,32,0)]:
            with self.assertRaises(ValueError):
                width.split_header('#define WIDTH 64', *shape)

    def test_separate_heads(self):
        sample = '''#define WIDTH 64
struct Point { signed char x[WIDTH]; };
float norm=inner(state,state);
struct Lexeme { Vector weights; };
for(int i=0;i<WIDTH;i++) {}
void consult('''
        self.assertEqual(width.split_header(sample,64,64,64),sample)
        out = width.split_header(sample,96,64,32)
        self.assertIn('x[32]',out)
        self.assertIn('norm32(state)',out)
        self.assertIn('i<64',out)
        self.assertIn('#define WIDTH 96',out)

    def test_interaction(self):
        self.assertEqual(effects(100,90,107,95),(-10,7,-2))
        self.assertEqual(sum(effects(100,90,107,95)),95-100)
