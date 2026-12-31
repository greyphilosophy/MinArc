"""Recreate hidden control inputs from the ELF, corpus and in-tree seeds."""

from graph import once
from runner import P, SEED, X, RS, sha, need, json, clock, elapsed
import re, hashlib


def seismic(geo):
    h = bytearray(4800)
    before = [0] * 48
    offset = 0
    record = -1
    for n in map(int, re.findall(r"\{(-?\d+),", (SEED / "learned.inc").read_text())):
        if n < 0:
            record += 1
            for j in range(-n):
                p = offset + 4 * j
                v = int.from_bytes(geo[p : p + 4], "big")
                for k in range(4):
                    h[(4 * j + k) * 25 + record] = ((v - before[j]) >> (8 * k)) & 255
                before[j] = v
        offset += abs(n) * 4
    need(record == 24 and offset == len(geo), "geometry")
    return h


def bootstrap(elf, corpus, cache):
    from pack import CONTROL
    import replay

    start = clock()
    base = elf.read_bytes()
    need(sha(base) == CONTROL, "hidden control")
    replay.reference(corpus, RS / "calgary.sha256")
    for name, expected in [
        ("signals", "c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b"),
        ("levels", "38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a"),
    ]:
        with (cache / name).open("rb") as f:
            need(hashlib.file_digest(f, "sha256").hexdigest() == expected, name)
    d = P("seed")
    d.mkdir()
    packet = seismic((corpus / "geo").read_bytes()) + base[14304:] + bytes(4)
    (d / "packet").write_bytes(packet)
    (d / "packed.run").write_bytes(base)
    (d / "side").write_bytes(packet[-22848:-18275])
    mask = min(
        json.loads((X / "shared.json").read_text())["rows"], key=lambda r: r["total"]
    )
    (d / "digits").write_bytes(bytes.fromhex(mask["digits"]))
    src = (SEED / "decoder.cpp").read_text().replace("4628", "4573")
    widths = next(l for l in src.splitlines() if "static const U8 widths[]" in l)
    pieces = widths.split(",")
    for j, v in [
        (32, 7),
        (34, 15),
        (43, 1),
        (48, 26),
        (58, 7),
        (59, 6),
        (62, 2),
        (66, 17),
        (67, 16),
        (76, 15),
        (79, 22),
        (82, 6),
        (104, 11),
        (106, 3),
        (113, 12),
        (118, 9),
        (120, 10),
    ]:
        pieces[j] = str(v)
    src = once(once(src, widths, ",".join(pieces)), "actual*3/4", "actual*10/16+5")
    (d / "template").write_text(src)
    expert = (SEED / "adaptive_expert.h").read_text()
    for a, b in [
        ("Channels=INPUTS+1", "Channels=INPUTS+2"),
        (
            "        float z=0;",
            "        {float z=features[0]+(1.0f)*features[16];features[17]=(__builtin_fabsf(z)*features[15])*.25f;}\nfloat z=0;",
        ),
        (
            "float e=(float(y)-prob)*(18.f/(16*(1<<RATE)));",
            "float e=(float(y)-prob)*(18.f/(16*(1<<RATE)));\nif(fnu>=10)e*=2.f;if(order==0)e*=1.90625f;",
        ),
        ("float step=e;", "float step=e;step*=((15387>>j)&1)?2.125f:5.875f;"),
        (
            "rows[j][k]+=step*features[k];",
            "{float a=step;a*=((103617>>k)&1)?0.140625f:0.359375f;rows[j][k]+=a*features[k];}",
        ),
    ]:
        expert = once(expert, a, b)
    (d / "adaptive_expert.h").write_text(expert)
    return elapsed(start)
