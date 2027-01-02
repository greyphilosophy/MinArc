"""Synthesize contiguous recurrent banks in the 32-neighbor neural reader."""
from ..capacity.models import specialize
from ..width_tiers.depth import generate
from ..word_retention.models import once

WIDTHS = (64, 128, 256)
HEADS = (1, 2, 4)
# Exact binary fractions. Shared 64-coordinate word projection.
RATES = {1: (12,), 2: (12, 14), 4: (12, 14, 10, 15)}


def layouts():
    for width in WIDTHS:
        for heads in HEADS:
            for groups in HEADS:
                if groups <= heads:
                    for fold in (False, True):
                        yield width, heads, groups, fold


def profile(width, heads, groups):
    if (width, heads, groups, False) not in layouts():
        raise ValueError('unknown bank geometry')
    return tuple(RATES[groups][i // (width // heads) // (heads // groups)]
                 for i in range(width))


def canonical():
    # Equal adjacent banks are fused before source generation. No
    # reassociation of the floating-point reductions is permitted.
    return list(dict.fromkeys((w, g, fold and w > 64)
                              for w, _, g, fold in layouts()))


def render(key):
    width, groups, fold = key
    if key not in canonical():
        raise ValueError(key)
    rates = profile(width, groups, groups)
    src, trie = generate('d32_fixed')
    if width != 64:
        src = once(src, '#define WIDTH 64', f'#define WIDTH {width}')
        src = specialize(src, 64, False)
    if fold:
        # All 64-wide slices feed the word learner in lane order.
        extra = ''.join(f'+state.v[i+{j}]' for j in range(64, width, 64))
        src = once(src, 'float v=state.v[i];',
                   f'float v=(state.v[i]{extra})*{64/width}f;')
    if groups > 1:
        factor = f'{rates[-1]/16}f'
        for i in reversed(range(1, width)):
            if rates[i-1] != rates[i]:
                factor = f'(i<{i}?{rates[i-1]/16}f:{factor})'
        src = once(src, '.75f*state.v[i]', factor+'*state.v[i]')
    return src, trie
