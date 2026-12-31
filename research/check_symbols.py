"""Compare the earlier pixel winner with a symbol offer on synthetic controls."""
import json
import random
import tempfile
from pathlib import Path
from bench_spatial import bench


def controls(modes=(33,41)):
    text = (b'A line of text about a little blue cat.\n' * 128)[:4096]
    binary = bytes(range(256)) * 16
    fixtures = dict(text=text, binary=binary, mixed=text[:2048]+binary[2048:],
                    repeat=b'Q'*4096, noise=random.Random(65).randbytes(4096))
    results = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for name, raw in fixtures.items():
            src = root/'src'
            src.write_bytes(raw)
            results[name] = bench(src, root/name, modes)
    return results


if __name__ == '__main__':
    print(json.dumps(controls(), indent=2))
