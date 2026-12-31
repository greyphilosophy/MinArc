from measure import *
import struct, shutil
import numpy as np

sys.path.insert(0, str(RS))
import link


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def build(d):
    t = time.monotonic()
    d = P(d)

    def cmd(*args, stdin=None, stdout=None):
        run(str(d) + "." + str(args[0]), list(args), d, stdin, stdout)

    base = P("base").read_bytes()
    need(
        digest("base")
        == "fc138ee18ab8029e550e33daad0ed94e3516fafa86c00f16be6dc6e098017eaa",
        "wrong seed",
    )
    seed = P("image").read_bytes()
    need(
        digest("image")
        == "4a6cbca5373fb847474f5f7a698e89f5cc10c49a307cf2f6318ee9dc63126430",
        "inner",
    )
    orig = seed[25224:]
    (d / "wrap").write_bytes(orig[-22903:-18275])
    raw = np.memmap(d / "raw15", dtype="u1", mode="r", shape=(18022496, 8))
    a = np.empty((len(raw), 4), dtype="u1")
    a[:, :2] = raw[:, 4:6]
    a[:, 2] = raw[:, 7]
    a[:, 3] = raw[:, 6]
    a.tofile(d / "trace")
    cmd("g++", "-O3", "-DJUMPS", SEED / "fork_stream.cpp", "-o", "encode")
    with open(d / "trace", "rb") as f:
        cmd("./encode", stdin=f)
    main = (d / "mapstream").read_bytes()
    packet = orig[:42581] + main + orig[-22903:]
    src = (
        (SEED / "decoder.cpp")
        .read_text()
        .replace("packet+539338", "packet+" + str(42581 + len(main)))
    )
    (d / "decoder.cpp").write_text(src)
    return pack_reader(d, base, seed, main, packet, t)


def pack_reader(d, base, seed, main, packet, t):
    """Link an already generated decoder and charge the complete packed image."""
    def cmd(*args, stdin=None, stdout=None):
        run(str(d) + "." + str(args[0]), list(args), d, stdin, stdout)

    shutil.copy(d / "expert.h", d / "adaptive_expert.h")
    (d / "payload").write_bytes(packet)
    cmd(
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
    cmd("gcc", "-c", SEED / "packet.S", "-o", "packet.o")
    cmd(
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
    need(inner.endswith(packet), "layout")
    front = len(inner) - len(packet)
    if str(d) == "control":
        need(
            inner == seed,
            (
                "inner mismatch",
                front,
                next((i for i, (a, b) in enumerate(zip(inner, seed)) if a != b), None),
            ),
        )
    n = front + 4800
    norm = link.filter_bytes(inner[:front])
    need(link.filter_bytes(norm, True) == inner[:front], "filter")
    digits = base[998:1102]
    (d / "digits").write_bytes(digits)
    masks = [int.from_bytes(s, "big") for s in digits.split(b"B")[:-1]]
    (d / "prefix.c").write_text(
        (SEED / "prefix.c").read_text().replace("25224", str(front))
    )
    shutil.copy(SEED / "host.c", d)
    cmd(
        "gcc",
        "-O3",
        "-ffp-contract=off",
        "-DHOST",
        "-DMIX_PREFIX",
        "-DDISCOVERY_MASK",
        f"-DLENGTH={n}",
        "-I",
        SEED,
        "host.c",
        "-o",
        "pack",
    )
    (d / "input").write_bytes(
        struct.pack(
            "<8f32Q4B",
            0.014,
            0.11,
            1.15e-10,
            0.6,
            2,
            1.25,
            1.24,
            0.04,
            *masks,
            0,
            0,
            3,
            42,
        )
        + norm
        + inner[front:n]
    )
    with open(d / "input", "rb") as f, open(d / "packed", "wb") as o:
        cmd("./pack", stdin=f, stdout=o)
    packed = (d / "packed").read_bytes()
    tail = inner[n:]
    (d / "payload").write_bytes(packed + tail)
    (d / "code.S").write_text(
        (SEED / "code.S").read_text().replace("557441", str(len(tail)))
    )
    cmd(
        "gcc",
        "-nostdlib",
        "-static",
        "-no-pie",
        "-Wl,--build-id=none",
        "-Wl,-T," + str(SEED / "loader.ld"),
        "-DSMALL",
        f"-DLENGTH={n}",
        f"-DFILTER_SIZE={front}",
        "-DNDIGITS=104",
        f"-DPACKED={len(packed)}",
        "code.S",
        "-o",
        "winner",
    )
    elf = link.strip(d / "winner")
    need(elf.endswith(digits + packed + tail), "outer")
    row = dict(
        name=str(d),
        main=len(main),
        packed=len(packed),
        front=front,
        total=len(elf),
        sha=digest(d / "winner"),
        inner=digest(d / "inner"),
        trace=digest(d / "trace"),
        wall=time.monotonic() - t,
    )
    print(row, flush=True)
    if str(d) == "control":
        need(elf == base, "control")
    (d / "row.json").write_text(json.dumps(row, indent=2))


if __name__ == "__main__":
    build(sys.argv[1])
