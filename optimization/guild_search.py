"""Bounded proposals. Only measured image sizes determine the winner."""
from itertools import product
from .optimizer import simplify_guild


def windows(n, width, count=3):
    blocks = n // width
    if blocks < 1 or count < 2:
        raise ValueError('need one complete block and at least two sample slots')
    return sorted({width * ((blocks-1)*i // (count-1)) for i in range(count)})


def synthesize(prefixes, suffixes):
    return list(dict.fromkeys(simplify_guild(a+b) for a,b in product(prefixes, suffixes)))


def rank(losses, work):
    """Mean excess over local oracle plus a fixed work tariff, in bits."""
    if not losses or len({len(v) for v in losses.values()}) != 1:
        raise ValueError('unaligned screen')
    oracle = [min(column) for column in zip(*losses.values())]
    if not oracle:
        raise ValueError('empty screen')
    return {k: sum(x-y for x,y in zip(row,oracle))/len(row)+work[k]
            for k,row in losses.items()}
