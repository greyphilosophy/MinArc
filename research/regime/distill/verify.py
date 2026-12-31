from pathlib import Path
import hashlib, json, subprocess, sys, struct
from link import st

HERE = Path(__file__).resolve().parent


def digest(b):
    return hashlib.sha256(b).hexdigest()


def check(name):
    root = Path("build-" + name).resolve()
    row = json.loads((root / "linked.json").read_text())
    s = (root / "reader/decoder.cpp").read_text()
    start = st.r.clock()
    packed = (root / "pack/packed").read_bytes()
    assert digest(packed) == row["sha"] and len(packed) == row["total"]
    assert (
        struct.unpack_from("<I", packed, 0x329)[0]
        == 0x400000 + row["loader"] + row["packed"]
    )
    template = (HERE.parent / "switching/compact3.py").read_text()
    template = template.replace("0x37B0", hex(row["loader"] + row["packed"]))
    for k, field in [("BASE", "sha"), ("INNER", "inner")]:
        old = next(l for l in template.splitlines() if l.startswith(k + " ="))
        template = template.replace(old, k + ' = "' + row[field] + '"')
    (root / "compact.py").write_text(template)
    output = subprocess.check_output(
        [
            sys.executable,
            "compact.py",
            "/tmp/mininspect/research/shortest_x86",
            "pack/packed",
            "best.run",
        ],
        cwd=root,
    )
    report = json.loads(output)
    assert digest((root / "best.run").read_bytes()) == report["sha"]
    (root / "compact.json").write_bytes(output)
    # Regenerate the predictions from the reader's actual expert implementation.
    head = s[s.index("// Residual logistic mixer") : s.index("struct ExpertView:")]
    (root / "model.h").write_text(head)
    code = (
        (HERE.parent / "switching/emit.cpp")
        .read_text()
        .replace('#include "three.h"', 'int fnu,order,c0;\n#include "model.h"')
    )
    code = code.replace(
        "unsigned p=e.forecast(v);",
        "fnu=v[6]>>8;order=v[6]&255;c0=v[7];unsigned p=e.forecast(v);",
    )
    code = code.replace(
        "../../dynamics_interval.h", str(HERE.parents[1] / "dynamics_interval.h")
    )
    (root / "emit.cpp").write_text(code)
    subprocess.run(
        ["g++", "-O3", "-ffp-contract=off", "-std=c++17", "emit.cpp", "-o", "emit"],
        cwd=root,
        check=True,
    )
    with (root / "forecast").open("wb") as f:
        subprocess.run(
            ["./emit", "/tmp/m15/signals", "/tmp/m15/levels"],
            cwd=root,
            stdout=f,
            check=True,
        )
    subprocess.run(["cmp", root / "forecast", name + ".tape"], check=True)
    main = Path(name).read_bytes()
    wrap = (root / "reader/payload").read_bytes()[-18275 - 4573 : -18275]
    st.decoder(root / "cached", Path("/tmp/risk/b0"), main, wrap, True, lambda _: s)
    raw = subprocess.check_output(["./image"], cwd=root / "cached")
    assert raw == Path("../raw").read_bytes()
    result = dict(
        name=name,
        sha=report["sha"],
        bytes=len((root / "best.run").read_bytes()),
        input_sha=digest(raw),
        length=len(raw),
        verification=st.r.elapsed(start),
    )
    (root / "verified.json").write_text(json.dumps(result))
    print(result)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    check(sys.argv[1])
