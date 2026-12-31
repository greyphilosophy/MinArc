"""Cross-check the packet using cached probabilities and the reader's own stream logic."""

import json, subprocess as sp
from seven import P, RS, SEED, need, sha, once, clock, elapsed, run, replay
from runner import link


def check(directory, cache, corpus):
    t = clock()
    report = json.loads((directory / "seven.json").read_text())
    best = min(report["rows"], key=lambda r: r["size"])
    d = directory / best["name"]
    _, ref = replay.reference(corpus, RS / "calgary.sha256")
    inner = (d / "inner").read_bytes()
    need(
        sha(inner) == best["inner"] == best["expanded"]
        and inner[best["front"] :] == (d / "payload").read_bytes(),
        "packet",
    )
    with (d / "trace").open("wb") as f:
        sp.run(
            ["./predict", cache / "signals", cache / "levels", "18022496"],
            cwd=d.parent,
            stdout=f,
            check=True,
        )
    need(sha((d / "trace").read_bytes()) == best["trace"], "probabilities")
    src = (d / "decoder.cpp").read_text()
    # The trace supplies probabilities only. Compare the recovered bit and
    # file index after the arithmetic decision, including implied events.
    src = once(src, "class Der{", "static U8 trace[72089984]; unsigned ti;\nclass Der{")
    src = once(
        src,
        "void start() {",
        """void start() {
      for (unsigned off=0;off<sizeof(trace);){
        long n;
        asm volatile("syscall":"=a"(n):"a"(0L),"D"(0L),"S"(trace+off),"d"(sizeof(trace)-off):"rcx","r11","memory");
        if(n<=0)exit(19);
        off+=n;
      }""",
    )
    src = once(
        src,
        "U3 b=post.forecast(pr)*2+1",
        "if(ti>=sizeof(trace))exit(16);U3 b=(trace[ti]+256*trace[ti+1])*2+1",
    )
    src = once(
        src,
        "post.learn(y);pru();",
        "if(ti>=sizeof(trace)||trace[ti+2]!=fnu||trace[ti+3]!=y)exit(17);ti+=4;",
    )
    anchor = "  for (Z i = 0; i < sizeof output;)"
    src = once(src, anchor, "if(ti!=sizeof(trace)||sp!=4573)exit(18);\n" + anchor)
    (d / "check.cpp").write_text(src)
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
        "check.cpp",
        "-o",
        "check.o"
    )
    run(
        d,
        "ld",
        "--build-id=none",
        "-T",
        SEED / "image.ld",
        "check.o",
        "packet.o",
        "-o",
        "check",
    )
    with (d / "trace").open("rb") as f:
        out = sp.check_output(["./check"], cwd=d, stdin=f)
    need(out == ref, "output")
    receipt = dict(
        mode="trace",
        elf=best["compact"],
        trace=best["trace"],
        output=sha(out),
        size=len(out),
        cost=elapsed(t),
    )
    (directory / "seven_trace.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (d / "trace").unlink()
    return receipt


if __name__ == "__main__":
    import sys

    print(check(*(P(p).resolve() for p in sys.argv[1:])))
