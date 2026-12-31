"""One packed reader for all correction tables. No payload-dependent linking."""

import json
import struct
from pathlib import Path

from ..recurrence.search import BASE, r
from ..followers.models import generate
from ..tempering import audit
from ..tempering.global_fit import configure
from .envelope import FIXED

CAPACITY = 1 << 20
HEADER = struct.Struct("<IIBB")
GEO = BASE["geo"]
SIDE = 22826

FILTER = """
static signed char correction[131072];
static unsigned correctionMask, correctionGrid, correctionHistory;
static unsigned prepareTable(const unsigned char *p) {
    unsigned count;
    __builtin_memcpy(&count,p+4,4);
    unsigned n=1u<<p[8];
    correctionMask=n-1;
    correctionGrid=p[9];
    p+=10;
    if (count==~0u) {
        for (unsigned i=0;i<n;i++)
            correction[i]=int((p[i/2]>>(4*(i&1)))&15)-8;
        return (n+1)/2;
    }
    for (unsigned j=0;j<count;j++,p+=3) {
        unsigned code=p[0]+256*p[1]+65536*p[2];
        correction[code>>4]=int(code&15)-8;
    }
    return count*3;
}
static unsigned corrected(unsigned p) {
    int low=p<16384?p:32767-p;
    int w=correction[(correctionHistory^(p>>11))&correctionMask];
    return int(p)+w*int(correctionGrid)*(low>>7);
}
"""


def encode(weights, grid, dense, length):
    n = len(weights)
    r.check(1 <= n <= 131072 and n & (n-1) == 0 and grid in (1, 4, 16))
    r.check(all(type(x) is int and -8 <= x <= 7 for x in weights))
    if dense:
        count = 0xffffffff
        data = bytearray((n+1)//2)
        for i, w in enumerate(weights):
            data[i//2] |= (w+8) << (4*(i % 2))
    else:
        data = b"".join(((i << 4) + w + 8).to_bytes(3, "little")
                        for i, w in enumerate(weights) if w)
        count = len(data)//3
    return HEADER.pack(length, count, n.bit_length()-1, grid) + data


def build(work, incumbent, teacher=BASE, *, render=generate, tap=0):
    r.check(type(tap) is int and 0 <= tap <= 8)
    start = r.clock()
    work.mkdir()
    raw = incumbent.read_bytes()
    r.check(r.sha256(raw).hexdigest() == teacher["sha"])
    packet = r.handoff(raw)[-(GEO + teacher["main"] + SIDE):]
    header = configure(work, audit.read("descent")["winner"],
                       audit.read("pool")["params"], 64)
    (work / "composition.h").write_text(header)
    expert, trie = render(teacher["name"])
    (work / "backoff.h").write_text(trie)
    for old, new in [
        ("return v>32767?32767:v;", "return corrected(v>32767?32767:v);"),
        ("void learn(U y){", "void learn(U y){correctionHistory=2*correctionHistory+y;"),
    ]:
        r.check(expert.count(old) == 1)
        expert = expert.replace(old, new)
    correction = FILTER
    if tap:
        correction = correction.replace("correctionHistory^(p>>11)",
            f"correctionHistory^(correctionHistory>>{tap})^(p>>11)")
        r.check(correction != FILTER)
    (work / "adaptive_expert.h").write_text(correction + expert)
    src = r.decoder(work, teacher["main"], True)
    old = f"auto bbStart=packet+{42581+teacher['main']};"
    r.check(src.count(old) == 1 and src.count("cursor=42581;") == 1)
    src = src.replace(old, f"""unsigned size;
    __builtin_memcpy(&size,packet+{GEO},4);
    cursor={GEO+HEADER.size}+prepareTable(packet+{GEO});
    auto bbStart=packet+cursor+size;""").replace("cursor=42581;", "")
    # Only bytes up through the first 4800 geo bytes enter the prefix coder.
    blank = packet[:GEO].ljust(CAPACITY, b"\0")
    inner = r.image(work, src, blank)
    best = min(json.loads((r.X / "shared.json").read_text())["rows"],
               key=lambda x: x["total"])
    masks = r.parse_masks(bytes.fromhex(best["digits"]))
    elf, packed, _ = r.outer(work, inner, blank[4800:], masks)
    outer = elf
    # Keep the unmodified mask loop and full digit string. Check the extra
    # 18 bytes against the physical file, not a forecast of linker prices.
    packed += 18
    r.check(len(outer) == CAPACITY - SIDE + 19102 + packed)
    r.check(outer.endswith(blank[4800:-4]))
    # Preserve p_memsz. Linux zero-fills the unused part of the load segment.
    prefix = outer[:-(CAPACITY-GEO-4)]
    # argv[0] aliases a NUL-terminated name in the invariant prefix.
    r.check(b"m\0" in (work / "payload").read_bytes()[:packed-18+GEO-4800])
    r.check(struct.unpack_from("<Q", prefix, 104)[0] == len(outer)+4)
    info = dict(packed=packed, fixed=FIXED, header=HEADER.size,
                cost=r.elapsed(start), prefix_sha=r.sha256(prefix).hexdigest())

    def link(weights, grid, dense, main):
        table = encode(weights, grid, dense, len(main))
        tail = table + main + packet[-SIDE:]
        r.check(len(tail)+GEO <= CAPACITY and tail.endswith(bytes(4)))
        blob = bytearray(prefix + tail[:-4])
        struct.pack_into("<Q", blob, 96, len(blob))
        r.check(len(blob) == FIXED + packed + len(main) + len(table))
        expected = inner[:-CAPACITY+GEO] + tail.ljust(CAPACITY-GEO, b"\0")
        r.check(r.handoff(blob) == expected)
        return bytes(blob)

    return info, link, packet[GEO:-SIDE]


def verify(folder, seed, corpus, records, teacher, *, standalone=True):
    from .envelope import physical_jobs
    from ..recurrence.runner import native

    info, link, stream = build(folder, seed, teacher)
    raw = link([0], 1, False, stream)
    info.update(total=len(raw), sha=r.sha256(raw).hexdigest())
    if teacher == BASE:
        r.check(info["packed"] == 13482 and len(raw) == 570420)
        r.check(info["sha"] == "1448257e97647e19727a824f64cb0032bd206c57162055f88d095e62b08f96f1")
    # Check both storage forms and the largest legal table address.
    verify_start = r.clock()
    for dense in (True, False):
        link([0]*131071 + [-8], 16, dense, stream)
    info["layout_checks"] = r.elapsed(verify_start)
    overhead = FIXED + info["packed"] + HEADER.size
    info["open"] = list(physical_jobs(records, len(raw), overhead))
    r.check(not info["open"])
    (folder / "control.run").write_bytes(raw)
    (folder / "fixed.json").write_text(json.dumps(info, indent=2))
    if standalone:
        info["native"] = native(folder / "control.run", info, corpus)
        (folder / "fixed.json").write_text(json.dumps(info, indent=2))
    return info
