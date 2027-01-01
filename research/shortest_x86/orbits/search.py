"""Exhaustive coefficient × depth search for the escape-time router."""
from .model import MANDELBROT, HOOK, baseline, once

BASE = 'd32_fixed'
GRID = {(f'a{a}d{d}' if (a,d) != (1,6) else 'partition'): (a,d)
        for a in (1,-1,2) for d in (3,6)}


def orbit(a, d):
    if (a, d) not in GRID.values():
        raise ValueError('outside the certified grid')
    code = once(MANDELBROT, 'age<6', f'age<{d}')
    if a != 1:
        for term in ('(ox*ox-oy*oy)', '2*ox*oy'):
            code = once(code, term+'/16', f'({a})*({term})/16')
    return code


def render(name):
    src, trie = baseline(BASE)
    if name == BASE:
        return src, trie
    code = '{' + orbit(*GRID[name]) + 'active=correction[age];}'
    return once(src, HOOK, code), trie
