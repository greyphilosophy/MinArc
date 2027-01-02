"""Cross-price four x86-64 prefixes, without constructing a runnable archive."""

import argparse
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

from ...precision import search as x
from ...tier_sharing.direct import configure, tuning, r, digest
from ...tempering.build import compile_inner
from ...inheritance.model import render as original
from ...word_retention.models import once
from .. import compact
from .ladder import GRID, render

GEO = "1391c41bd25b92783e15ceaabd111cbef0e044346b5344c2be65117cc6612ad3"


def price(w, geo, musl, name, length):
    if not __debug__ or digest(geo) != GEO or not 0 < length < 3141622:
        raise ValueError("need pinned GEO, positive stream length and checks enabled")
    w.mkdir(mode=0o700)

    def run(cwd, prog, *args):
        cmd = {
            "g++": "x86_64-linux-gnu-g++-14",
            "gcc": "x86_64-linux-gnu-gcc",
            "ld": "x86_64-linux-gnu-ld",
        }[prog]
        if prog == "ld":
            args = (*args, musl)
        subprocess.run([cmd, *args], cwd=cwd, check=True)

    header = configure(
        w, tuning.read("descent")["winner"], tuning.read("pool")["params"], 64
    )
    (w / "composition.h").write_text(header)
    reader = w / "reader"
    reader.write_text(compact.edit(reader.read_text(), 1))
    src, trie = render(name)
    src = once(
        src, "norm=__builtin_sqrtf(norm);", 'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));'
    )
    if name == "single_keep":
        assert src == original("single_keep")[0]
    src = src.replace(
        "assert(std::isfinite(state.v[i]) && __builtin_fabsf(memory.v[i])<=1.00001f);",
        "if(!__builtin_isfinite(state.v[i]) || __builtin_fabsf(memory.v[i])>1.00001f)__builtin_trap();",
    ).replace(
        "assert(filled<window && window<=capacity);",
        "if(filled>=window || window>capacity)__builtin_trap();",
    )
    (w / "backoff.h").write_text(trie)
    # Tail bytes omitted from pricing. Only length affects inner reader offsets.
    (w / "main").write_bytes(bytes(length))
    packet = geo.read_bytes() + bytes(22826)
    best = min(
        json.loads((r.X / "shared.json").read_text())["rows"], key=lambda d: d["total"]
    )
    costs = []
    for cols in (True, False):
        with patch.object(x, "run", run):
            inner, payload = compile_inner(w, packet, cols, src, 0)
        assert inner.endswith(payload)
        n = len(inner) - len(payload) + 4800
        front = n - 4800
        data = x.normalize(inner[:front]) + inner[front:n]
        assert data[-4800:] == packet[:4800]
        host = (
            (r.X / "counts/host.c")
            .read_text()
            .replace("30024", str(n))
            .replace("25224", str(front))
        )
        (w / "host.c").write_text(host)
        subprocess.run(
            [
                "gcc",
                "-O3",
                "-ffp-contract=off",
                "-I",
                r.X / "counts",
                "host.c",
                "-o",
                "host",
            ],
            cwd=w,
            check=True,
        )
        masks = r.parse_masks(bytes.fromhex(best["digits"]))
        for key, speed in [(0, 115), (87, 107)]:
            if key:
                for i, j in [(1, 4), (20, 21)]:
                    masks[i], masks[j] = masks[j], masks[i]
            packed = len(x.pack(w, data, masks, float(f"{speed}e-12"), 32, 0))
            costs.append(
                dict(
                    columns=cols,
                    key=key,
                    packed=packed,
                    projected_total=length + 61369 + packed,
                )
            )
    return costs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("geo", type=Path)
    parser.add_argument("libc", type=Path, help="x86-64 musl libc.a")
    parser.add_argument("name", choices=["single_keep", *GRID])
    parser.add_argument("length", type=int)
    a = parser.parse_args()
    costs = price(
        a.output.resolve(), a.geo.resolve(), a.libc.resolve(), a.name, a.length
    )
    (a.output / "costs.json").write_text(json.dumps(costs, indent=2) + "\n")
    print(a.name, min(c["projected_total"] for c in costs))


if __name__ == "__main__":
    main()
