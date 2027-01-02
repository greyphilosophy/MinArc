"""Logical lexical work on the pinned single-bank byte outcomes."""
from pathlib import Path
from struct import Struct

# Each record is sixteen little-endian unsigned shorts. The observation is
# the low bit of field zero. The file ID is the high byte of field six.
BYTE = Struct('<' + 'B12xB18x' * 8)


def counts(path):
    words = set()
    age_tags = lookups = 0
    spelling = bytearray()
    with Path(path).open('rb') as f:
        while block := f.read(256 * 4096):
            for record in BYTE.iter_unpack(block):
                if record[1] >= 10:
                    continue
                c = 0
                for bit in record[::2]:
                    c = 2*c + (bit & 1)
                if 97 <= (c | 32) <= 122 or c >= 128:
                    spelling.append(c)
                elif spelling:
                    lookups += 1
                    age_tags += len(words)
                    # Before filling, each distinct eligible word adds a row.
                    # After filling, eviction never changes the row count.
                    if len(words) < 4096 and len(spelling) <= 24:
                        words.add(bytes(spelling))
                    spelling.clear()
    return dict(lookups=lookups, age_tags=age_tags, resident=len(words))


if __name__ == '__main__':
    import sys
    from ..suffix.screen import signals
    cache = Path(sys.argv[1])
    signals(cache)
    print(counts(cache))
