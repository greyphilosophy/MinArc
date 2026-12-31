"""Reprice the generated reader with the exact pinned compact Calgary loader."""

from graph import once
from runner import SEED, RS, link, need, sha, run, P, clock, elapsed
import struct, json, shutil, subprocess

CONTROL = "3c884a51b8c2975df7ae4877b38f8524ca3b1f0bfc3652eac42f5a650d7ee393"


def layout(seed, front, packed, tail):
    # Keep the absolute BSS base fixed when possible. Move it by whole
    # pages if the enlarged file would overlap the writable segment.
    need(sha(seed) == CONTROL, "loader")
    h = bytearray(seed[:1086])
    need(tail.endswith(bytes(4)), "zero suffix")
    size = len(h) + len(packed) + len(tail) - 4
    delta = max(0, (size + 4 + 4095 - 0x8C000) // 4096) * 4096

    def put(off, x, fmt="I"):
        struct.pack_into("<" + fmt, h, off, x)

    for off in (136, 144, 0xEF, 0x11F, 0x173, 0x18C, 0x1C9, 0x351):
        put(off, struct.unpack_from("<I", seed, off)[0] + delta)
    put(96, size)
    put(104, size + 4)
    put(160, 0x20CF818 + front - 25416)
    first = (0x25549F0 + delta) & 65535
    need(first + front + 4800 < 65536, "narrow address comparison")
    for off, n in [(0x150, front), (0x326, front + 4800), (0x360, front - 4)]:
        put(off, first + n, "H")
    put(0x331, 0x400000 + len(h) + len(packed))
    put(0x373, front + 4800)
    put(0x380, len(tail))
    put(0x390, 0x400000 + len(h) + len(packed) + tail.index(b"m\0"))
    return bytes(h) + packed + tail[:-4]


def build(seed, work, main, pic, unit, *, trace_digest="auto", limit=None):
    t = clock()
    base = (seed / "packed.run").read_bytes()
    template = (seed / "template").read_text()
    need(
        sha(template.encode())
        == "7313fdcac83ceaa3767b5bfd9c999e8abc19e93ec4021bbfe0333df6de4c365e",
        "template",
    )
    prefix = (seed / "packet").read_bytes()
    need(
        sha(prefix)
        == "ac325e8e683d5d02f116e6577ebda8006f3518834c84c1286af3de64e0217cee",
        "packet",
    )
    packet = prefix[:link.PREFIX_BYTES] + main + prefix[-22848:-18275] + pic
    src = link.for_stream(template, len(main))
    src = once(src, "#define PATCH_UNIT 3", f"#define PATCH_UNIT {unit}")
    d = work / str(unit)
    d.mkdir()
    shutil.copy(work / "adaptive_expert.h", d)
    (d / "decoder.cpp").write_text(src)
    (d / "payload").write_bytes(packet)
    run(
        d,
        "g++",
        "-I.",
        "-I",
        SEED,
        "-I",
        RS / "src",
        "-DPOLICY=0",
        *link.FLAGS,
        "-c",
        "decoder.cpp",
        "-o",
        "decoder.o",
    )
    run(d, "gcc", "-c", SEED / "packet.S", "-o", "packet.o")
    run(
        d,
        "ld",
        "--build-id=none",
        "-T",
        SEED / "image.ld",
        "decoder.o",
        "packet.o",
        "-o",
        "inner",
    )
    inner = link.strip(d / "inner")
    need(inner.endswith(packet), "inner layout")
    front = len(inner) - len(packet)
    norm = link.filter_bytes(inner[:front])
    need(link.filter_bytes(norm, True) == inner[:front], "filter")
    (d / "prefix.c").write_text(
        (SEED / "prefix.c").read_text().replace("25224", str(front))
    )
    shutil.copy(SEED / "host.c", d)
    run(
        d,
        "gcc",
        "-O3",
        "-ffp-contract=off",
        "-DHOST",
        *([] if limit is None else [f"-DPACK_LIMIT={limit}"]),
        "-DMIX_PREFIX",
        "-DDISCOVERY_MASK",
        f"-DLENGTH={front+4800}",
        "-I",
        SEED,
        "host.c",
        "-o",
        "pack",
    )
    digits = (seed / "digits").read_bytes()
    need(
        sha(digits)
        == "775df14b67c2139b7f394f3d8deea09721b94c9d25fe17adcbf2ffb0a9d625f1",
        "masks",
    )
    masks = [int.from_bytes(x, "big") for x in digits.split(b"B")[:-1]]
    params = struct.pack(
        "<8f32Q4B", 0.014, 0.11, 1.15e-10, 0.6, 2, 1.25, 1.24, 0.04, *masks, 0, 0, 3, 42
    )
    try:
        packed = run(d, "./pack", data=params + norm + packet[:4800])
    except subprocess.CalledProcessError as error:
        if limit is not None and error.returncode == 73 and len(error.output) == limit:
            return None
        raise
    elf = layout(base, front, packed, packet[4800:])
    (d / "winner").write_bytes(elf)
    row = dict(
        name=str(d),
        main=len(main),
        pic=len(pic),
        packed=len(packed),
        front=front,
        total=len(elf),
        sha=sha(elf),
        inner=sha(inner),
        trace=sha((work / "trace").read_bytes()) if trace_digest == "auto" else trace_digest,
        cost=elapsed(t),
    )
    need(
        row["total"] == 1082 + 37781 + 4573 + len(main) + len(pic) + len(packed), "bill"
    )
    (d / "row.json").write_text(json.dumps(row))
    print(row, flush=True)
    return row
