from build import *


def check(d, native=False):
    d = P(d)
    row = json.loads((d / "row.json").read_text())
    need(
        row["sha"] == digest(d / "winner") and row["inner"] == digest(d / "inner"),
        "hash",
    )
    args = [
        "python3",
        RS / "replay.py",
        d / "winner",
        "corpus",
        "--manifest",
        RS / "calgary.sha256",
    ]
    if native:
        run(str(d) + ".native", args + ["--out", "native.json"])
        return
    run(
        str(d) + ".handoff",
        args + ["--inner", d / "inner", "--out", d / "handoff.json"],
        stdout=sp.DEVNULL,
    )

    def cmd(*args, stdout=None):
        run(str(d) + ".check." + str(args[0]), list(args), d, stdout=stdout)

    s = (d / "decoder.cpp").read_text()
    for a, b in [
        ("class Der{", 'extern "C" const U8 trace[];unsigned ti;\nclass Der{'),
        ("U3 b=post.forecast(pr)*2+1", "U3 b=(trace[ti]+trace[ti+1]*256)*2+1"),
        (
            "post.learn(y);pru();",
            "if(ti>=72089984 || trace[ti+2]!=fnu || trace[ti+3]!=y)exit(17);ti+=4;",
        ),
        (
            "  for (Z i = 0; i < sizeof output;)",
            "if(ti!=72089984 || sp!=4628)exit(18);\n  for (Z i = 0; i < sizeof output;)",
        ),
    ]:
        s = link.replace_one(s, a, b)
    (d / "check.cpp").write_text(s)
    (d / "check.S").write_text(
        (SEED / "packet.S").read_text()
        + '.section .rodata,"a"\n.global trace\ntrace:\n.incbin "trace"\n'
    )
    (d / "payload").write_bytes((d / "inner").read_bytes()[row["front"] :])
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
        "check.cpp",
        "-o",
        "check.o"
    )
    cmd("gcc", "-c", "check.S", "-o", "trace.o")
    cmd(
        "ld",
        "--build-id=none",
        "-T",
        SEED / "image.ld",
        "check.o",
        "trace.o",
        "-o",
        "check",
    )
    with open(d / "output", "wb") as f:
        cmd("./check", stdout=f)
    need(
        digest(d / "output")
        == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
        "output",
    )
    for n in ["trace.o", "check"]:
        (d / n).unlink()
    (d / "exact.json").write_text(
        json.dumps(
            dict(
                output=digest(d / "output"),
                size=(d / "output").stat().st_size,
                trace=digest(d / "trace"),
                elf=row["sha"],
            )
        )
    )


if __name__ == "__main__":
    check(sys.argv[1], len(sys.argv) > 2)
