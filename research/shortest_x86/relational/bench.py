"""Run in an empty scratch directory, passing corpus, joint build and trace."""

import hashlib, json, os, resource, shutil, sys, time
from pathlib import Path as P
from picture import ROOT, SEED, OPTIONS, prepare, encode
from search import discover, emit, directory, specialize

sys.path.insert(0, str(ROOT / "curvature"))
from build import pack_reader, digest, need, run, link


def charge():
    a, b = (resource.getrusage(k) for k in (0, -1))
    return [a.ru_utime + b.ru_utime, a.ru_stime + b.ru_stime, time.monotonic()]


def trial(d, joint, trace, rule, extra, option, picture, fit, cached):
    d.mkdir()
    start = time.monotonic()
    base = (joint / "winner").read_bytes()
    seed = (joint / "inner").read_bytes()
    orig = seed[25320:]
    (d / "trace").symlink_to(trace)
    shutil.copy(joint / "expert.h", d)
    (d / "wrap").write_bytes(orig[-22903:-18275])
    src = specialize(prepare(d, option), fit)
    encoder = specialize((SEED / "fork_stream.cpp").read_text(), fit)
    (d / "fork_fields.h").write_text(
        specialize((SEED / "fork_fields.h").read_text(), fit)
    )
    if extra:
        encoder = encoder.replace(
            "static int implied", extra + "\nstatic int implied"
        ).replace(
            "int v=entry(b,off);", "int v=repeat_column(b,off);if(v<0)v=entry(b,off);"
        )
        encoder = encoder.replace("96*24+360*16", str(8064 + rule))
        src = link.replace_one(src, "class Der{", extra + "\nclass Der{")
        src = link.replace_one(
            src,
            "U8 c=0;\nfor(int i=0;i<8;i++){",
            "if(predicted<0)predicted=repeat_column(output+1991901,dst-1991901u);\nU8 c=0;\nfor(int i=0;i<8;i++){",
        )
    (d / "stream.cpp").write_text(encoder)
    if rule in cached:
        shutil.copy(cached[rule], d / "mapstream")
    else:
        run(
            "compile",
            ["g++", "-O3", "-DJUMPS", "-I", SEED, "stream.cpp", "-o", "encode"],
            d,
        )
        with trace.open("rb") as f:
            run("main", ["./encode"], d, f)
        cached[rule] = d / "mapstream"
    main = (d / "mapstream").read_bytes()
    packet = orig[:42581] + main + orig[-22903:-18275] + picture
    src = link.replace_one(src, "packet+539338", "packet+" + str(42581 + len(main)))
    (d / "decoder.cpp").write_text(src)
    pack_reader(d, base, seed, main, packet, start)
    row = json.loads((d / "row.json").read_text())
    need(
        row["total"] == 1102 + row["packed"] + 37781 + len(main) + 4628 + len(picture),
        "accounting",
    )
    return dict(row, pic=len(picture), extra_bits=rule)


def inputs(corpus, joint, trace):
    expected = b"".join(
        (corpus / name).read_bytes() for name in sorted(os.listdir(corpus))
    )
    need(
        hashlib.sha256(expected).hexdigest()
        == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
        "corpus",
    )
    for path, sha in [
        (trace, "dbffca3eb80be72e0670a22bf9fa3cb844f4c0a0dd1e7756440de382120e10ae"),
        (
            joint / "expert.h",
            "b8df7ca1a665f5aaf7b040178840e783110e0fbe457e847b575a4bda61071c5a",
        ),
        (
            joint / "inner",
            "d6d613c8fd818512f4a9546631753cf1d762930e258a1f8a9a252927cd45217b",
        ),
        (
            joint / "winner",
            "183b88a7b83dac121c5ac428f3bfc51044ad1bc84d8435438b134a32bc5bd65a",
        ),
    ]:
        need(digest(path) == sha, "wrong input " + str(path))
    return expected


def build_grid(corpus, joint, trace, pics):
    inputs(corpus, joint, trace)
    row, refs = discover((corpus / "OBJ2").read_bytes())
    need(row is not None and refs, "missing structure")
    print(row, refs, flush=True)
    fit = directory((corpus / "OBJ2").read_bytes(), refs[0])
    need(refs[0][3] == "big" and fit[3] == 96, "unsupported directory")
    P("layout.json").write_text(json.dumps([row, fit]))
    cached = {}
    rows = []
    for p in pics:
        picture = P("p" + str(p) + "/stream").read_bytes()
        for mode in range(3):
            before = charge()
            bits = (row[3] - 1) * (row[2] - [row[2], 3, 4][mode]) * 8
            out = trial(
                P(f"b{p}_{mode}"),
                joint,
                trace,
                bits,
                emit(row, mode),
                OPTIONS[p],
                picture,
                fit,
                cached,
            )
            if p == mode == 0:
                need(out["sha"] == digest(joint / "winner"), "control")
            out["cost"] = [x - y for x, y in zip(charge(), before)]
            rows.append(out)
            P("rows.json").write_text(json.dumps(rows, indent=2))
    return rows


def benchmark(corpus, joint, trace, workers=3):
    from concurrent.futures import ThreadPoolExecutor

    started = charge()
    inputs(corpus, joint, trace)
    pic = (corpus / "PIC").read_bytes()

    def raster(i):
        return encode(P("p" + str(i)), pic, OPTIONS[i])

    with ThreadPoolExecutor(workers) as pool:
        sizes = list(pool.map(raster, range(len(OPTIONS))))
    mid = charge()
    rows = build_grid(corpus, joint, trace, range(len(OPTIONS)))
    best = min(rows, key=lambda r: r["total"])
    end = charge()

    def diff(a, b):
        return [round(x - y, 6) for x, y in zip(a, b)]

    report = dict(
        layout=json.loads(P("layout.json").read_text()),
        sizes=sizes,
        rows=rows,
        selected=best["name"],
        screen=diff(mid, started),
        grid=diff(end, mid),
        total=diff(end, started),
    )
    P("report.json").write_text(json.dumps(report, indent=2) + "\n")
    return best


if __name__ == "__main__":
    print(benchmark(*(P(s).resolve() for s in sys.argv[1:])))
