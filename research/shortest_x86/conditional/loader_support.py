"""Loader primitives used by the conditional build, extracted from MinArc 9c445c9."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import os
import time
import subprocess
import tempfile


@dataclass(frozen=True)
class Stage:
    a: int
    b: int
    lo: int
    hi: int

    def domain(self, x):
        return self.lo <= x <= self.hi

    def image(self, x):
        if not self.domain(x):
            raise ValueError("outside instruction domain")
        return self.a * x + self.b

    def inverse(self, goals):
        if not self.a:
            return set(range(self.lo, self.hi + 1)) if self.b in goals else set()
        return {
            x
            for y in goals
            for x, r in [divmod(y - self.b, self.a)]
            if not r and self.domain(x)
        }

    def residual(self, y, x):
        return y - self.image(x)


def backward(stages, goals):
    for s in reversed(stages):
        goals = s.inverse(goals)
        if not goals:
            break
    return goals


def choose(costs):
    return min(range(len(costs)), key=costs.__getitem__)


def tail(data):
    return len(data) - len(data.rstrip(b"\0"))


def handoff(blob):
    # Only called on output of the digest-pinned loader builder.
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "restore"
        path.write_bytes(blob)
        path.chmod(0o700)
        with subprocess.Popen(
            ["./restore"],
            cwd=work,
            env={},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
        ) as child:
            try:
                exe = Path("/proc") / str(child.pid) / "exe"
                deadline = time.monotonic() + 120
                while child.poll() is None and time.monotonic() < deadline:
                    if "memfd:" in os.readlink(exe):
                        inner = exe.read_bytes()
                        argv = exe.with_name("cmdline").read_bytes()
                        if (
                            not argv
                        ):  # Linux can expose the new exe before arg_end is set.
                            time.sleep(0.005)
                            continue
                        break
                    time.sleep(0.005)
                else:
                    raise ValueError("no exec")
            finally:
                if child.poll() is None:
                    child.kill()
            if child.stdout.read() or argv != b"m\0":
                raise ValueError(
                    ("handoff contract", argv[:50], len(blob), sha256(blob).hexdigest())
                )
        return inner
