"""Build a complete alternative using the typeset experiment's frozen streams."""

import sys, hashlib, time, json, struct, subprocess, resource
from pathlib import Path
from side_dynamics import run


def rows(data, tape, widths, step, coef, bias):
    starts = [111261, 880032, 2238715, 2291876, 1593288]
    for f, l, p, c, d, y in struct.iter_unpack("<6I", tape):
        if l == 0xFFFFFFFF:
            assert y
            continue
        s = max(starts[f], 1 + data.rfind(b"\n", starts[f], d))
        end = d + 1
        while data[end] > 32:
            end += 1
        col = d - s
        assert data[d] == (10 if y else 32)
        key = 2 * ((p - 97) // 3) + (c < 97) if f < 2 else 0
        if f == 0:
            left = sum(widths[b] for b in data[s:d])
            right = sum(widths[b] for b in data[d + 1 : end])
            bin = min(63, (left + right * coef // 16 + bias) // step)
        else:
            bin = min(100, col + (end - d - 1) * (2 if f == 1 else 4) // 4) // (
                5 if f == 1 else 3
            )
        yield f, bin * 32 + key, y


def build(base, parent, work, main_name="main", extra=None):
    import stream_attack as st, typeset

    start = st.r.clock()
    best = min(
        (line.split() for line in (work / "width.log").read_text().splitlines()),
        key=lambda v: int(v[0]),
    )
    _, step, coef, bias = map(int, best[:4])
    widths = list(map(int, best[5:]))
    main = (work / main_name).read_bytes()
    data = (work / "raw").read_bytes()
    assert (
        hashlib.sha256(data).hexdigest()
        == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
    )
    tape = (work / "events").read_bytes()
    assert (
        run(list(rows(data, tape, (work / "widths").read_bytes(), 13, 12, 0)), 0)
        == (work / "wrap").read_bytes()
    )
    wrap = bytes(run(list(rows(data, tape, widths, step, coef, bias)), 0))

    def edit(code):
        code = typeset.reader(code, widths, step)
        code = st.r.once(code, "col+actual*3/4", f"col+actual*{coef}/16+{bias}")
        return extra(code) if extra else code

    inner = st.decoder(parent / "reader", base, main, wrap, False, edit)
    result = st.package(parent / "pack", inner, main, wrap)
    result["build"] = st.r.elapsed(start)
    (parent / "receipt.json").write_text(json.dumps(result))
    start = st.r.clock()
    fast = st.decoder(parent / "test", base, main, wrap, True, edit)
    actual = subprocess.check_output(["./image"], cwd=parent / "test")
    assert data == actual
    result["replay"] = st.r.elapsed(start)
    result["sha256"] = hashlib.sha256(actual).hexdigest()
    (parent / "result.json").write_text(json.dumps(result))


if __name__ == "__main__":
    checkpoint, base, work, parent = map(lambda x: Path(x).resolve(), sys.argv[1:])
    sys.path.insert(0, str(checkpoint))
    parent.mkdir()
    (parent / "forecast").symlink_to(work / "forecast")
    build(base, parent, work)
