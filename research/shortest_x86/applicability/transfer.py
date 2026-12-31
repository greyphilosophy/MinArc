"""Independent seeds for training and transfer of a second-order generator."""

import json, random
from .bench import search, clock, elapsed


def evaluate(out):
    import numpy as np

    t = clock()
    mem = {}
    rows = []
    for seed, full in [(17, True), (39, False)]:
        steps = np.frombuffer(random.Random(seed).randbytes(32768), dtype=np.uint8) % 4
        data = steps.cumsum(dtype=np.uint8).cumsum(dtype=np.uint8).tobytes()
        _, row = search(data, mem, full, explore=0)
        rows.append(row)
    out.write_text(json.dumps(dict(rows=rows, cost=elapsed(t)), indent=2) + "\n")


if __name__ == "__main__":
    from pathlib import Path
    import sys

    evaluate(Path(sys.argv[1]))
