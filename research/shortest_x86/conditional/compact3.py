"""Retarget the bounded integer loader search to the combined program."""

import hashlib, sys, json, resource, time
from pathlib import Path
from struct import pack_into
from hashlib import sha256

BASE = "41884c31b7e16672a02a57552698a3f767c124684d669dc7e44c9559fe18424a"


# Adapted from MinArc integer_constraints.search, revision 93150b6.
# The packed-input end moves to 0x4037b0 for this measured layout.
def search(b, images=None):
    from loader_support import Stage, backward, choose, tail
    from elf_frontier import classify

    if sha256(b).hexdigest() != BASE:
        raise ValueError("unrecognized loader")
    # RDX = 0 after the complete write. Solve for DH then copy to R8.
    flags = Stage(256, 0, 0, 255)
    modes = [b""] + [
        bytes([0xB6, x, 0x52, 0x41, 0x58]) for x in sorted(flags.inverse({4096}))
    ]
    # After reading 32 masks, ESI is the cursor minus 120.
    cursor = 0x3E6
    for _ in range(32):
        cursor = b.index(66, cursor) + 1
    anchor = cursor - 120
    offsets = Stage(1, anchor, -128, 127)
    # A debug-only memfd name may be empty. Preserve argv[0] verbatim.
    zeros = {i for i in range(950, anchor + 128) if b[i] == 0}
    disp = min(
        backward(
            [offsets, Stage(1, 0x400000, 0, 2**31 - 1)], {0x400000 + i for i in zeros}
        ),
        key=abs,
    )
    alias = b.index(b"m\0", 950)
    rows = []
    for code in modes:
        for share in ([0, 1, 2] if disp == 0 else [0, 1]):
            d = bytearray(b)
            if code:
                d[0x390:0x396] = b""
                d[0x38E:0x38E] = code
                for pos in (0x372, 0x37F):
                    d[pos] -= 1
            shrink = len(b) - len(d)
            if share:
                del d[948 - shrink : 950 - shrink]
                d[0x364] = disp % 256
            direct = int(share == 2)
            if direct:
                # Zero residual makes MOV EDI,ESI equivalent to LEA EDI,[RSI+0].
                d[0x362:0x365] = bytes.fromhex("89 f7")
                d[0x32E] -= 1  # jne .fail crosses this site
            shift = len(b) - len(d)
            for pos, old in [
                (0xEA, 998),
                (0x329, 0x37B0),
                (0x38A - direct, alias if share else 948),
            ]:
                pack_into("<I", d, pos, 0x400000 + old - shift)
            pack_into("<Q", d, 104, len(d))
            for k in range(tail(d) + 1):
                f = bytearray(d[: len(d) - k])
                pack_into("<Q", f, 96, len(f))
                if (
                    classify(f) != "unresolved"
                    or f[950 - shift :] + bytes(k) != b[950:]
                ):
                    raise ValueError("invalid layout")
                rows.append(
                    (
                        dict(short=bool(code), shared=share, zeros=k, size=len(f)),
                        bytes(f),
                    )
                )
    if images is not None:
        images.extend(f for _, f in rows)
    j = choose([r["size"] for r, _ in rows])
    return rows[j][1], dict(rows=[r for r, _ in rows], winner=j, disp=disp, alias=alias)
