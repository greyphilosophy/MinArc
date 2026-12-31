"""Measure the complete search process and its descendants with wait4."""

from pathlib import Path
import sys, subprocess, os, time, json

if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    target.mkdir()
    args = [
        sys.executable,
        Path(__file__).resolve().with_name("screen.py"),
        *[Path(s).resolve() for s in sys.argv[2:5]],
        *sys.argv[5:],
    ]
    t = time.monotonic()
    child = subprocess.Popen(args, cwd=target)
    _, status, u = os.wait4(child.pid, 0)
    child.returncode = os.waitstatus_to_exitcode(status)
    record = dict(
        wall=time.monotonic() - t,
        user=u.ru_utime,
        system=u.ru_stime,
        peak_kib=u.ru_maxrss,
        status=child.returncode,
        native="--native" in args,
    )
    (target / "screen.json").write_text(json.dumps(record, indent=2))
    sys.exit(child.returncode)
