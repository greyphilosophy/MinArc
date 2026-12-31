"""Materialize only in an empty workspace with a trusted Calgary seed."""

from build import *
import hashlib

BASE = "fc138ee18ab8029e550e33daad0ed94e3516fafa86c00f16be6dc6e098017eaa"
INNER = "4a6cbca5373fb847474f5f7a698e89f5cc10c49a307cf2f6318ee9dc63126430"
SIGNALS = "c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b"
LEVELS = "38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a"


def recover():
    need(digest("base") == BASE, "seed hash")
    b = P("base").read_bytes()
    P("digits").write_bytes(b[998:1102])
    P("payload").write_bytes(b[1102:])
    run(
        "recovery.compile",
        [
            "gcc",
            "-nostdlib",
            "-static",
            "-no-pie",
            "-Wl,--build-id=none",
            "-Wl,-T," + str(SEED / "loader.ld"),
            "-DSMALL",
            "-DCHECK",
            "-DLENGTH=30024",
            "-DFILTER_SIZE=25224",
            "-DNDIGITS=104",
            "-DPACKED=13127",
            SEED / "code.S",
            "-o",
            "recover",
        ],
    )
    with open("image", "wb") as f:
        run("recovery", ["./recover"], stdout=f)
    need(digest("image") == INNER, "image")


def verify_inputs():
    need(digest("base") == BASE and digest("image") == INNER, "seed")
    for line in (RS / "calgary.sha256").read_text().splitlines():
        h, n = line.split()
        need(digest(P("corpus") / n) == h, n)
    for name, h in [("signals", SIGNALS), ("levels", LEVELS)]:
        with open(P("cache") / name, "rb") as f:
            need(hashlib.file_digest(f, "sha256").hexdigest() == h, name)


def prepare(seed, corpus, cache):
    need(not any(P.cwd().iterdir()), "use an empty working directory")
    shutil.copy(seed, "base")
    P("corpus").symlink_to(P(corpus).resolve())
    P("cache").symlink_to(P(cache).resolve())
    recover()
    verify_inputs()
    for d, expert0 in [
        ("control", SEED / "adaptive_expert.h"),
        ("transfer", RS / "out/tiematrix2/expert.h"),
    ]:
        P(d).mkdir()
        shutil.copy(expert0, P(d) / "expert.h")
        forecast(P(d))
        build(d)
        from check import check

        check(d)


if __name__ == "__main__":
    prepare(*sys.argv[1:])
