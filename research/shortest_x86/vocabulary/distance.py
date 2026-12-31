"""All LRU capacity thresholds from one pass of the word trace."""
import json
from pathlib import Path
import sys

from .profile import tokens
from ..suffix.models import r


def histogram(words):
    # A one at the most recent position for each live type. The number of
    # ones after its previous position is the LRU reuse distance.
    latest = {}
    tree = [0]*(len(words)+1)
    required = [0]

    def update(p, delta):
        while p < len(tree):
            tree[p] += delta
            p += p & -p

    for i, word in enumerate(words,1):
        pos = latest.get(word)
        if pos:
            p = pos
            rank = len(latest)+1
            while p:
                rank -= tree[p]
                p -= p & -p
            required[rank] += 1
            update(pos,-1)
        else:
            required.append(0)
        latest[word] = i
        update(i,1)
    return required


def measure(path):
    start = r.clock()
    words = tokens(path)
    bins = histogram(words)
    possible = sum(bins)
    r.check(possible == len(words)-len(bins)+1)
    thresholds = {}
    samples = {}
    boundary = {}
    hits = 0
    for n, count in enumerate(bins):
        hits += count
        for percent in (90,95,99,100):
            if str(percent) not in thresholds and hits*100 >= percent*possible:
                thresholds[str(percent)] = n
                boundary[str(percent)] = [hits-count,hits]
        if n in (512,2048,4096,8192,16384,len(bins)-1):
            samples[str(n)] = hits
    prices = {str(k):optimal(bins,k,1) for k in (0,1,2,4,8)}
    return dict(possible=possible,thresholds=thresholds,hits=samples,
                boundary=boundary,prices=prices,cost=r.elapsed(start))


def optimal(bins,p,q):
    """Minimize q times avoidable misses plus p times capacity."""
    if not bins or p < 0 or q <= 0:
        raise ValueError('expected a histogram and nonnegative price')
    misses = sum(bins)
    best = (q*misses,0)
    for n in range(1,len(bins)):
        misses -= bins[n]
        best = min(best,(q*misses+p*n,n))
    return best[1]


if __name__ == '__main__':
    print(json.dumps(measure(Path(sys.argv[1])),indent=2))
