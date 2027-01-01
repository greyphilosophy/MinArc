"""Replay against a private rank trace, with legacy and extended packets."""

from pathlib import Path
from hashlib import sha256
import struct, subprocess, sys
import numpy as np


def select(costs):
    return min(range(len(costs)), key=costs.__getitem__)


assert select([2, 1]) == 1 and select([1, 1]) == 0 and select([1, 2]) == 0
raw = Path("ranks.bin").read_bytes()
assert (
    sha256(raw).hexdigest()
    == "f9f20def52f6ac31d281036c15f5274f259906febdaac1f1ce594f06d7154c03"
)
a = np.frombuffer(raw, "<u2")
tags = np.packbits(
    np.fromiter(
        (b for x in a.tolist() for b in ((0,) if x < 128 else (1, int(x >= 1152)))),
        dtype="u1",
    )
).tobytes()
assert len(tags) == 62845
tiers = [
    [Path(f"{lo}-{i}.chunk").read_bytes() for i in range(10)] for lo in (0, 128, 1152)
]
costs = [[len(c) for c in row] for row in tiers]
assert costs == [
    [
        int(line.split()[-1])
        for line in Path("sizes").read_text().splitlines()[i : i + 10]
    ]
    for i in (0, 10, 20)
]
for name, ids, expected in [
    ("legacy", [0] * 3, 433197),
    ("winner", list(map(select, costs)), 433193),
]:
    parts = [row[i] for row, i in zip(tiers, ids)]
    models = [192 + i if i else 82 for i in ids]
    packet = (
        struct.pack("<I4B3I", len(a), 4, *models, *map(len, parts))
        + tags
        + b"".join(parts)
    )
    assert len(packet) == expected
    Path(name + ".bin").write_bytes(packet)
    print(name, models, len(packet), sha256(packet).hexdigest(), flush=True)
    subprocess.run(
        [sys.executable, "-I", "-S", "decode.py", name + ".bin", "decoded.bin"],
        check=True,
    )
    assert Path("decoded.bin").read_bytes() == raw
