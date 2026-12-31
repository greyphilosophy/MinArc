"""Apply only causal rule expressions to the shipped-style reader."""

from pathlib import Path
import sys, json

sys.path.insert(0, str(Path("../../old").resolve()))
import stream_attack as st


def apply(s, rules):
    expr = {1: "order", 5: "(fails&31)", 9: "((fails&1)^y)", 14: "(c0>>4)", 19: "k"}
    ops = ["", "", ""]
    for j, k, eq, inv, factor in rules:
        if j not in (1, 5, 9, 14, 19, 20, 21):
            raise ValueError("unsupported plan dimension")
        if j >= 20:
            var, target = ("j", "step") if j == 20 else ("k", "a")
            other = 2 - factor if inv else 1.0
            ops[j - 19] += f"{target}*=(({k}>>{var})&1)?{factor}f:{other}f;"
            continue
        if expr[j] is None:
            raise ValueError("phase unavailable")
        op = ("!=" if inv else "==") if eq else (">" if inv else "<=")
        index = max(j - 17, 0)
        target = ["e", "step", "a"][index]
        ops[index] += f"if({expr[j]}{op}{k}){target}*={factor}f;"
    s = st.r.once(s, "if(fnu>=10)e*=2.f;", "if(fnu>=10)e*=2.f;" + ops[0])
    s = st.r.once(s, "float step=e;", "float step=e;" + ops[1])
    if ops[2]:
        s = st.r.once(
            s,
            "rows[j][k]+=step*features[k];",
            "{float a=step;" + ops[2] + "rows[j][k]+=a*features[k];}",
        )
    return s


def build(name, rules):
    path = Path("build-" + name).resolve()
    path.mkdir()
    start = st.r.clock()
    old = Path("../post/run3/reader")
    s = apply((old / "decoder.cpp").read_text(), rules)
    main = Path(name).read_bytes()
    s = st.r.once(s, "packet+539241", "packet+" + str(42581 + len(main)))
    wrap = (old / "payload").read_bytes()[-18275 - 4573 : -18275]
    inner = st.decoder(
        path / "reader", Path("/tmp/risk/b0"), main, wrap, False, lambda _: s
    )
    report = st.package(path / "pack", inner, main, wrap)
    report.update(build=st.r.elapsed(start), rules=rules)
    (path / "linked.json").write_text(json.dumps(report))
    return report


if __name__ == "__main__":
    for line in open(sys.argv[1]):
        col = line.split()
        rules = []
        for i in range(2, len(col), 5):
            rules.append([*map(int, col[i : i + 4]), float(col[i + 4])])
        build(col[0], rules)
