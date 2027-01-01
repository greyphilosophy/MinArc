"""Extract the private repeat-rank trace from MinArc's cached signals."""
import hashlib
from pathlib import Path
import re
import sys

import numpy as np

if __package__:
    from .bench import REFERENCE
else:
    from bench import REFERENCE


def ranks(words):
    # Fenwick tree over most recent occurrences, one live position per word.
    last = {}
    tree = [0] * (len(words)+1)

    def add(i, delta):
        while i < len(tree):
            tree[i] += delta
            i += i & -i

    for i, word in enumerate(words, 1):
        if word in last:
            j = last[word]
            rank = len(last)
            while j:
                rank -= tree[j]
                j -= j & -j
            yield rank
            add(last[word], -1)
        last[word] = i
        add(i, 1)


def main(path, dest):
    signals = np.memmap(path, dtype='<u2', mode='r').reshape(-1, 8, 16)
    packed = np.packbits((signals[:, :, 0] & 1).astype('u1'), axis=1)
    data = packed.ravel()[signals[:, 0, 6] >> 8 < 10].tobytes()
    words = [m[0] for m in re.finditer(rb'[a-zA-Z\x80-\xff]+', data)
             if m.end() < len(data) and len(m[0]) <= 24]
    raw = np.fromiter(ranks(words), dtype='<u2').tobytes()
    if hashlib.sha256(raw).hexdigest() != REFERENCE:
        raise ValueError('wrong signal cache')
    Path(dest).write_bytes(raw)


if __name__ == '__main__':
    main(*sys.argv[1:])
