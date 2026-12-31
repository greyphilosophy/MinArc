"""Measure the linked cost of moving the shared update into the reader."""

from .parallel import vectorize
from .joint import (
    H,
    clock,
    elapsed,
    image,
    outer,
    compact,
    handoff,
    masks,
    variants,
    sha,
    require,
    model,
)
import json, sys, shutil
from pathlib import Path


def price(root, seed, winner):
    t = clock()
    root.mkdir()
    words = masks((seed / "packed.run").read_bytes())
    payload = (winner / "payload").read_bytes()
    src = (
        (seed / "reader")
        .read_text()
        .replace("packet+538972", "packet+538903")
        .replace("#define PATCH_UNIT 3", "#define PATCH_UNIT 2")
    )
    label, code, table, _ = next(
        v for v in variants(src, (seed / "c").read_text()) if v[0] == "columns"
    )
    header = model((seed / "adaptive_expert.h").read_text(), "loop1")
    rows = []
    for name in ["reference", "simd"]:
        stamp = clock()
        d = root / name
        d.mkdir()
        for n in ["fork.h", "image.ld", "learned.inc"]:
            shutil.copy(seed / n, d / n)
        (d / "c").write_text(table)
        (d / "adaptive_expert.h").write_text(
            vectorize(header) if name == "simd" else header
        )
        inner = image(d, code, payload)
        elf, packed, digits = outer(d, inner, payload[4800:], words)
        out = compact(elf, words, digits)
        require(
            handoff(out) == inner and len(out) == 1080 + packed + len(payload) - 4804,
            "handoff",
        )
        if name == "reference":
            require(
                sha(out) == json.loads((H / "joint_verified.json").read_text())["elf"],
                "reference",
            )
        (d / "program.run").write_bytes(out)
        rows.append(
            dict(
                name=name,
                packed=packed,
                total=len(out),
                sha=sha(out),
                timing=elapsed(stamp),
            )
        )
    (root / "price.json").write_text(
        json.dumps(dict(rows=rows, total=elapsed(t)), indent=2) + "\n"
    )


if __name__ == "__main__":
    price(*(Path(p).resolve() for p in sys.argv[1:]))
