"""Recreate hidden control inputs from the ELF, corpus and in-tree seeds."""

from graph import hidden_sources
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
    src, expert = hidden_sources(SEED)
    (d / "template").write_text(src)
    (d / "adaptive_expert.h").write_text(expert)
    return elapsed(start)
