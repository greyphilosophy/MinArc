"""Run a trusted Calgary program with no trace, stdin or environment."""

from pathlib import Path
from hashlib import sha256
import subprocess, tempfile, time, resource, json, sys


def verify(program, digest, expected):
    start = time.monotonic()
    blob = program.read_bytes()
    assert sha256(blob).hexdigest() == digest
    raw = expected.read_bytes()
    assert (
        sha256(raw).hexdigest()
        == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
    )
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "candidate"
        path.write_bytes(blob)
        path.chmod(0o700)
        with subprocess.Popen(
            [path],
            cwd=folder,
            env={},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as proc:
            while True:
                try:
                    out, err = proc.communicate(timeout=60)
                    break
                except subprocess.TimeoutExpired:
                    try:
                        state = Path(f"/proc/{proc.pid}/stat").read_text().split()
                        print(
                            round(time.monotonic() - start),
                            state[13],
                            state[14],
                            state[23],
                            file=sys.stderr,
                            flush=True,
                        )
                    except FileNotFoundError:
                        pass
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            print(
                proc.returncode,
                len(out),
                len(err),
                usage.ru_utime,
                usage.ru_stime,
                file=sys.stderr,
            )
            assert proc.returncode == 0, proc.returncode
            assert not err, err[:128]
            assert out == raw, (len(out), sha256(out).hexdigest())
            assert list(Path(folder).iterdir()) == [path]
    cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(
        elf=digest,
        size=len(blob),
        output=sha256(out).hexdigest(),
        bytes=len(raw),
        wall=time.monotonic() - start,
        user=cpu.ru_utime,
        system=cpu.ru_stime,
        max_process_KiB=cpu.ru_maxrss,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    print(
        json.dumps(verify(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])), indent=2)
    )
