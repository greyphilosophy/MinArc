import sys, subprocess
import stream_attack as st
from pathlib import Path
import json


def build(m, k):
    name = f"p{m}_{k+3}"
    path = Path("build-" + name)
    path.mkdir()
    main = Path("main" + str(m)).read_bytes()
    s = (
        Path("base.cpp")
        .read_text()
        .replace("packet+538991", "packet+" + str(42581 + len(main)))
    )
    if m >= 4:
        table = ",".join(map(str, Path("actions").read_bytes()))
        s = st.r.once(
            s,
            "class Der{",
            "static const unsigned char action[1024]={" + table + "};\nclass Der{",
        )
        s = st.r.once(
            s,
            "else if(x<=mid)",
            "else if(((action[fnu*64+c0/4]>>(2*(c0%4)))&3)<2)y=(action[fnu*64+c0/4]>>(2*(c0%4)))&1;else if(x<=mid)",
        )
        m -= 4
    if m:
        rule = ["", "u<128?u/8:0", "u<256?u/16:0", "u<5&&u>0?-1:0"][m]
        s = st.r.once(
            s,
            "U3 b=post.forecast(pr)*2+1,mid=",
            f"int P=post.forecast(pr),u=P<16384?P:32767-P,d={rule};U3 b=(P+(P<16384?d:-d))*2+1,mid=",
        )
    for x in (0.53125, 1.46875, 0.5625, 1.4375):
        y = x * 2 ** (k if x in (0.53125, 1.46875) else -k)
        s = st.r.once(s, str(x) + "f", str(y) + "f")
    wrap = bytes.fromhex(Path("side.hex").read_text())
    inner = st.decoder(
        path.resolve() / "reader", Path("b0"), main, wrap, False, lambda _: s
    )
    row = st.package(path.resolve() / "pack", inner, main, wrap)
    (path / "linked.json").write_text(json.dumps(row))
    subprocess.run([sys.executable, "price.py", name], check=True)


if __name__ == "__main__":
    from optimizer import NAMES

    for name in NAMES:
        build(int(name[1]), int(name[3]) - 3)
