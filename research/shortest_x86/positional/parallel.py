"""Benchmark host-only shared updates on the frozen joint-hidden menu."""

from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
import hashlib, json, os, subprocess, sys, time, shutil
from .joint import H, X, clock, elapsed, require, model, sha, run


def vectorize(src):
    start = src.index(
        "        for(int j=0;j<LAYERS;j++){", src.index("void learn(U y)")
    )
    end = src.index("#if PPM_DEPTH", start)
    old = src[start:end]
    require("15387" in old and "103617" in old, "update")
    return src[:start] + """
#if POLICY != 0
#error shared updates require policy zero
#endif
        float delta[2][Channels];
        for(int b=0;b<2;++b){
            float step=e*(b?2.125f:5.875f);
            for(int k=0;k<Channels;++k)
                delta[b][k]=(step*(((103617>>k)&1)?0.140625f:0.359375f))*features[k];
        }
        using Vec=float __attribute__((vector_size(16)));
        for(int j=0;j<LAYERS;++j){
            float *a=rows[j],*b=delta[(15387>>j)&1];
            int k=0;
            for(;k+4<=Channels;k+=4){
                Vec p,q;
                __builtin_memcpy(&p,a+k,16);
                __builtin_memcpy(&q,b+k,16);
                p+=q;
                __builtin_memcpy(a+k,&p,16);
            }
            for(;k<Channels;k++)a[k]+=b[k];
        }
""" + src[end:]


def available():
    return (
        int(
            next(
                l.split()[1]
                for l in Path("/proc/meminfo").read_text().splitlines()
                if l.startswith("MemAvailable:")
            )
        )
        // 1024
    )


def slots(free, limit):
    return min(limit, max(0, (free - 1024) // 128))


def schedule(work, items, limit):
    pending = list(reversed(items))
    active = set()
    results = {}
    peak = 0
    with ThreadPoolExecutor(max_workers=limit) as pool:
        while pending or active:
            while pending and len(active) < slots(available(), limit):
                active.add(pool.submit(work, pending.pop()))
            if not active:
                raise MemoryError("insufficient headroom for one worker")
            peak = max(peak, len(active))
            done, active = wait(active, return_when=FIRST_COMPLETED)
            for future in done:
                key, value = future.result()
                results[key] = value
    return dict(peak=peak, rows=[results[k] for k in items])


def bench(root, seed, cache, limit=2):
    require(1 <= limit <= len(os.sched_getaffinity(0)), "worker count")
    start = clock()
    root.mkdir()
    src = (seed / "adaptive_expert.h").read_text()
    require(sha(src.encode()) == (H / "sources.sha256").read_text().split()[0], "seed")
    for n, h in json.loads((H / "cache.json").read_text()).items():
        with (cache / n).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == h, n)
    refs = {
        r["name"]: r["trace"]
        for r in json.loads((H / "joint.json").read_text())["rows"]
    }
    report = {"setup": elapsed(start)}
    for mode in ("base", "simd"):
        t = clock()
        for name in refs:
            d = root / mode / name
            d.mkdir(parents=True)
            code = model(src, name)
            (d / "model.h").write_text(vectorize(code) if mode == "simd" else code)
            run(
                d,
                "g++",
                "-O3",
                "-fno-strict-aliasing",
                "-ffp-contract=off",
                "-DTRACE_ONLY",
                "-I",
                d,
                X / "conditional/emit.cpp",
                "-o",
                "emit",
            )
        report[mode + "_build"] = elapsed(t)
    report.update(compare(root, refs, limit, cache))
    report["total"] = elapsed(start)
    (root / "report.json").write_text(json.dumps(report, indent=2) + "\n")


def frontier(report):
    # Compare elapsed and CPU for identical output programs.
    rates = {
        name: (v["timing"]["wall"], v["timing"]["cpu"])
        for name, v in report.items()
        if isinstance(v, dict) and "timing" in v
    }
    return [
        name
        for name, (wall, cpu) in rates.items()
        if not any(
            a <= wall and b <= cpu and (a < wall or b < cpu) for a, b in rates.values()
        )
    ]


def compare(root, refs, limit, cache):
    report = {}

    def evaluate(name):
        d = root / mode / name
        t = time.monotonic()
        with subprocess.Popen(
            [d / "emit", cache / "signals", cache / "levels"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as p:
            digest = hashlib.file_digest(p.stdout, "sha256").hexdigest()
            msg = p.stderr.read().decode()
            require(p.wait() == 0 and digest == refs[name], name + msg)
        return name, dict(
            name=name,
            wall=time.monotonic() - t,
            child_cpu=float(msg.split()[1]),
            trace=digest,
            host_bytes=(d / "emit").stat().st_size,
        )

    for label, mode, count in [
        ("baseline", "base", 1),
        ("vector", "simd", 1),
        ("parallel", "simd", limit),
        ("parallel_base", "base", limit),
    ]:
        t = clock()
        report[label] = schedule(evaluate, list(refs), count)
        report[label]["timing"] = elapsed(t)
        print(label, report[label]["timing"], flush=True)
        (root / "partial.json").write_text(json.dumps(report, indent=2) + "\n")
    report["frontier"] = frontier(report)
    return report


if __name__ == "__main__":
    bench(*(Path(x).resolve() for x in sys.argv[1:4]), int(sys.argv[4]))


def prepare(root, seed, cache, limit, names, simd):
    """Produce the exact tapes consumed by joint.py, without changing reader code."""
    start = clock()
    require(1 <= limit <= len(os.sched_getaffinity(0)), "worker count")
    refs = {
        r["name"]: r["trace"]
        for r in json.loads((H / "joint.json").read_text())["rows"]
    }
    root.mkdir()
    require(
        shutil.disk_usage(root).free > len(names) * 72089984 + 128 * 1024**2,
        "tape space",
    )

    def produce(name):
        d = root / name
        d.mkdir()
        code = model((seed / "adaptive_expert.h").read_text(), name)
        (d / "model.h").write_text(vectorize(code) if simd else code)
        run(
            d,
            "g++",
            "-O3",
            "-fno-strict-aliasing",
            "-ffp-contract=off",
            "-DTRACE_ONLY",
            "-I",
            d,
            X / "conditional/emit.cpp",
            "-o",
            "emit",
        )
        with (d / "tape").open("wb") as out:
            subprocess.run(
                [d / "emit", cache / "signals", cache / "levels"],
                stdout=out,
                check=True,
            )
        with (d / "tape").open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == refs[name], name)
        return name, name

    report = schedule(produce, names, limit)
    report["timing"] = elapsed(start)
    return report
