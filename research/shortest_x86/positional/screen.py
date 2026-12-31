"""Fixed-block mixed-radix screen for the hidden-projection checkpoint."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time


def screen(data, stride, width, delta):
    # The layout ID selects stride, block width and whether to predict the
    # previous value. Each block stores an 8-bit origin and 8-bit radix-1.
    packed = bytearray()
    out = bytearray(len(data))
    for col in range(stride):
        seq = data[col::stride]
        if delta:
            seq = bytes((x-y) % 256 for x, y in zip(seq, b'\0'+seq))
        for start in range(0, len(seq), width):
            block = seq[start:start+width]
            origin = min(block)
            base = max(block)-origin+1
            n = 0
            for x in block:
                n = n * base + x-origin
            packed.extend((origin, base-1))
            packed.extend(n.to_bytes(((base**len(block)-1).bit_length()+7)//8, 'big'))
    pos = 0
    for col in range(stride):
        prev = 0
        for start in range(col, len(data), stride*width):
            origin, r = packed[pos:pos+2]
            base = r+1
            idx = range(start, min(len(data), start+stride*width), stride)
            size = ((base**len(idx)-1).bit_length()+7)//8
            pos += 2
            n = int.from_bytes(packed[pos:pos+size], 'big')
            pos += size
            for i in reversed(idx):
                n, v = divmod(n, base)
                out[i] = v+origin
            if delta:
                for i in idx:
                    prev = out[i] = (prev+out[i]) % 256
    if pos != len(packed) or out != data:
        raise ValueError('block round trip')
    return len(packed)+1


def study(root):
    start = time.process_time()
    for line in Path(__file__).with_name('sources.sha256').read_text().splitlines():
        digest, name = line.split()
        if name in ('c', 'packet') and sha256((root/name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    p = (root/'packet').read_bytes()
    table = bytes(map(int, re.findall(r'\d+', (root/'c').read_text()))).ljust(1024, b'\0')
    report = {}
    for name, data in [('main', p[42581:538972]), ('side', p[538972:-18275]),
                       ('state', table)]:
        rows = [(screen(data, s, w, d), s, w, d) for s in (1, 4)
                for w in (8, 16, 32, 64, 128, 256) for d in (False, True)]
        report[name] = dict(raw=len(data), best=min(rows), candidates=len(rows))
    report['cpu'] = time.process_time()-start
    return report


if __name__ == '__main__':
    print(json.dumps(study(Path(sys.argv[1])), indent=2))
