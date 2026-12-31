"""Standalone Linux x86-64 portfolio with a reusable encoder-only history."""

import argparse, json, platform, random, struct, subprocess, tempfile, zlib
from pathlib import Path

from .. import standalone as s
from ..bench_deflate import cases, clock, elapsed, digest
from .policy import PLANS, certificate, choose, feature, learn, schedule

BLOCK = 32768
HERE = Path(__file__).resolve().parent


def transform(raw, plan):
    import numpy as np

    x = np.frombuffer(raw, dtype=np.uint8).copy()
    for w in plan:
        if w:
            x[w:] = x[w:] - x[:-w]
    return x.tobytes()


def fragment(raw, last):
    z = zlib.compressobj(9, wbits=-15)
    return z.compress(raw) + z.flush(zlib.Z_FINISH if last else zlib.Z_FULL_FLUSH)


def replay(blob, data):
    t = clock()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "read"
        s.write(path, blob)
        run = subprocess.run(
            [path],
            cwd=tmp,
            env={},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
        )
        if run.stdout != data or run.stderr:
            raise ValueError("native mismatch")
    return elapsed(t)


def search(data, memory, exhaustive=False, explore=2):
    start = clock()
    old, base = s.choose(data)
    reader = s.HEADER + 8 + len(s.compile_reader("applicable")[1])
    report = dict(
        target=digest(data),
        length=len(data),
        baseline=base,
        reader=reader,
        blocks=[],
        offers=[],
    )
    offers = [("legacy", old)]
    if data and reader + 4 + 2 * ((len(data) + BLOCK - 1) // BLOCK) < len(old):
        streams, filtered, plans = [], [], []
        for off in range(0, len(data), BLOCK):
            raw = data[off : off + BLOCK]
            key = feature(raw)
            order, samples = schedule(memory, key, explore)
            if exhaustive:
                order += sorted(set(range(len(PLANS))) - set(order))
            sizes = {}
            best = None
            for i in order:
                result = transform(raw, PLANS[i])
                encoded = fragment(result, off + BLOCK >= len(data))
                sizes[i] = len(encoded)
                if best is None or len(encoded) < len(best):
                    best, index, block = encoded, i, result
            learn(memory, key, sizes)
            streams.append(best)
            filtered.append(block)
            plans.append(bytes(PLANS[index]))
            report["blocks"].append(
                dict(
                    key=key,
                    explore=samples,
                    order=order,
                    prices=list(sizes.values()),
                    winner=index,
                )
            )
        header = struct.pack("<I", len(plans)) + b"".join(plans)
        for mode, parts in [
            ("reset", streams),
            ("solid", [zlib.compress(b"".join(filtered), 9, -15)]),
        ]:
            body = b"".join(parts)
            if zlib.decompress(body, -15) != b"".join(filtered):
                raise ValueError("fragment join")
            image = s.image(header + body, "applicable")
            cert = certificate(len(old), reader, [len(x) for x in parts], len(plans))
            if cert["margin"] != len(old) - len(image):
                raise ValueError("price mismatch")
            report[mode] = cert
            offers.append((mode, image))
    else:
        report["excluded_by_floor"] = True
    selected = choose([len(blob) for _, blob in offers])
    report.update(
        encode=elapsed(start),
        selected=offers[selected][0],
        total=len(offers[selected][1]),
    )
    for name, blob in offers:
        report["offers"].append(
            dict(
                name=name, total=len(blob), sha=digest(blob), decode=replay(blob, data)
            )
        )
    return offers[selected][1], report


def benchmark(folder, out):
    import numpy as np

    start = clock()
    out.mkdir()
    history = {}
    results = {}
    for name, data in cases(folder):
        if name == "calgary-solid":
            solid = data
            break
        if name in ("ramp", "pair", "greeting", "noise", "mixed"):
            continue
        _, results[name] = search(data, history, True)
    # A separate cold run prevents per-member training from leaking into it.
    for name, memory, full in [
        ("cold", {}, False),
        ("warm", json.loads(json.dumps(history)), False),
        ("all", {}, True),
    ]:
        image, results[name] = search(solid, memory, full)
        print(name, len(image), flush=True)
        s.write(out / (name + ".run"), image)
    rng = random.Random(37)
    for name, data in [
        (
            "walk",
            np.cumsum(
                np.frombuffer(rng.randbytes(98304), dtype=np.uint8) % 4, dtype=np.uint8
            ).tobytes(),
        ),
        ("noise", rng.randbytes(65536)),
        ("constant", b"x" * 65536),
    ]:
        _, results[name] = search(data, history, False)
    report = dict(
        results=results,
        cost=elapsed(start),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        python=platform.python_version(),
        numpy=np.__version__,
        gcc=subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
    )
    (out / "results.json").write_text(json.dumps(report) + "\n")
    (out / "memory.json").write_text(json.dumps(history) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["bench", "search", "audit", "rescue"])
    ap.add_argument("source", nargs="?", type=Path)
    ap.add_argument("out", nargs="?", type=Path)
    ap.add_argument("--memory", type=Path)
    ap.add_argument("--explore", type=int, default=2)
    for opt in ("seed", "forecast", "prior-stdout"):
        ap.add_argument("--" + opt, type=Path)
    args = ap.parse_args()
    if args.mode == "audit":
        from .audit import verify

        print(verify())
    elif args.source is None or args.out is None:
        ap.error("provide input and fresh output directory")
    elif args.mode == "rescue":
        if not (args.seed and args.forecast and args.prior_stdout):
            ap.error("rescue requires --seed, --forecast and --prior-stdout")
        from .rescue import run

        run(
            args.out.resolve(), args.seed, args.forecast, args.prior_stdout, args.source
        )
    elif args.mode == "bench":
        benchmark(args.source, args.out)
    else:
        memory = json.loads(args.memory.read_text()) if args.memory else {}
        args.out.mkdir()
        blob, report = search(args.source.read_bytes(), memory, explore=args.explore)
        s.write(args.out / "winner.run", blob)
        for name, obj in [("memory", memory), ("results", report)]:
            (args.out / (name + ".json")).write_text(json.dumps(obj) + "\n")


if __name__ == "__main__":
    main()
