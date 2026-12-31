"""Meter one pinned standalone Calgary replay, preserving failures."""

import json, resource, subprocess, sys, tempfile, time
from pathlib import Path
from hashlib import sha256

PIN = "15183dcab0d77feb8cec43ce00fadae4ad1cb9433c587fbfd558e4312ec6d89c"
TARGET = "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"


def digest(data):
    return sha256(data).hexdigest()


def snapshot():
    def read(path, key):
        for line in Path(path).read_text().splitlines():
            if line.startswith(key + " "):
                return int(line.split()[1])
        raise ValueError(key)

    return [read("/proc/meminfo", "MemAvailable:"), read("/proc/vmstat", "oom_kill")]


def main(program, cal, receipt):
    start = time.monotonic()
    blob = program.read_bytes()
    if len(blob) != 571248 or digest(blob) != PIN:
        raise ValueError("program")
    parts = []
    for line in (
        (Path(__file__).resolve().parents[2] / "calgary.sha256")
        .read_text()
        .splitlines()
    ):
        h, name = line.split()
        data = (cal / name).read_bytes()
        if digest(data) != h:
            raise ValueError(name)
        parts.append((name, data))
    raw = b"".join(b for _, b in parts)
    if digest(raw) != TARGET or len(parts) != 14:
        raise ValueError("corpus")
    samples = []
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "candidate"
        path.write_bytes(blob)
        path.chmod(0o700)
        samples.append([0, *snapshot()])
        with subprocess.Popen(
            [path],
            cwd=folder,
            env={},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as p:
            while True:
                try:
                    out, err = p.communicate(timeout=2)
                    break
                except subprocess.TimeoutExpired:
                    samples.append([round(time.monotonic() - start, 2), *snapshot()])
        samples.append([round(time.monotonic() - start, 2), *snapshot()])
        clean = list(Path(folder).iterdir()) == [path]
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    offset = 0
    checks = {}
    for name, b in parts:
        checks[name] = out[offset : offset + len(b)] == b
        offset += len(b)
    ok = p.returncode == 0 and not err and clean and out == raw and all(checks.values())
    r = dict(
        elf=PIN,
        size=len(blob),
        output=digest(out),
        bytes=len(out),
        exit=p.returncode,
        stderr=len(err),
        clean=clean,
        files=checks,
        exact=ok,
        user=u.ru_utime,
        system=u.ru_stime,
        max_process_KiB=u.ru_maxrss,
        wall=time.monotonic() - start,
        monitor_cpu=time.process_time(),
        initial=samples[0],
        lowest=min(samples, key=lambda s: s[1]),
        final=samples[-1],
        samples=len(samples),
    )
    with receipt.open("x") as f:
        json.dump(r, f, indent=2)
        f.write("\n")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
