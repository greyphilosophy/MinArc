"""Benchmark a trusted, standalone MinArc Linux Calgary executable.

Full replay compares the output of an unmodified native execution with the
fourteen inputs. With --inner, test only the handoff, using Linux procfs to
inspect the image after exec and terminating the child before full replay.
Run in a fresh interpreter for per-process high-water RSS. No sandboxing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile
import time

TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
FILES = 'bib book1 book2 geo news obj1 obj2 paper1 paper2 pic progc progl progp trans'.split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(corpus, manifest):
    records = []
    raw = bytearray()
    rows = Path(manifest).read_text().splitlines()
    for name, line in zip(FILES, rows, strict=True):
        expected, item = line.split()
        require(item == name, 'Calgary order mismatch')
        data = (Path(corpus) / name).read_bytes()
        require(sha(data) == expected, f'bad reference: {name}')
        records.append(dict(name=name, offset=len(raw), size=len(data), sha256=expected))
        raw.extend(data)
    require(len(raw) == 3141622 and sha(raw) == TARGET, 'wrong corpus')
    return records, raw


def handoff(pid, expected):
    """Capture the actual post-exec image, not a separately linked variant."""
    proc = Path('/proc') / str(pid)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        exe = os.readlink(proc / 'exe')
        if 'memfd:' in exe:
            break
        time.sleep(.003)
    else:
        raise TimeoutError('no memfd exec within 30 seconds')
    os.kill(pid, signal.SIGSTOP)
    # WNOWAIT leaves final process accounting for wait4.
    event = os.waitid(os.P_PID, pid, os.WSTOPPED | os.WEXITED | os.WNOWAIT)
    require(event.si_code == os.CLD_STOPPED, 'child did not stop after exec')
    require(os.readlink(proc / 'exe') == exe, 'unexpected second exec')
    data = (proc / 'exe').read_bytes()
    require(data == expected, 'inner image differs')
    cmd = (proc / 'cmdline').read_bytes()
    require(cmd == b'm\0', 'unexpected argv')
    require(not (proc / 'environ').read_bytes(), 'nonempty environment')
    fds = sorted(int(p.name) for p in (proc / 'fd').iterdir())
    require(fds == [0, 1, 2], 'extra descriptor at handoff')
    return dict(inner_bytes=len(data), inner_sha256=sha(data), argv=['m'],
                environment={}, descriptors=fds, memfd=exe,
                observed='after exec, before output')


def stats(usage, wall):
    return dict(wall_s=wall, user_s=usage.ru_utime, system_s=usage.ru_stime,
                cpu_s=usage.ru_utime + usage.ru_stime,
                peak_kib=usage.ru_maxrss)


def run_child(td, expected):
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        started = time.monotonic()
        p = subprocess.Popen(['./candidate'], cwd=td, env={}, close_fds=True,
                             stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
        captured = None
        try:
            if expected is not None:
                captured = handoff(p.pid, expected)
        finally:
            if expected is not None:
                try:
                    os.kill(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            _, status, usage = os.wait4(p.pid, 0)
            p.returncode = os.waitstatus_to_exitcode(status)
            child = stats(usage, time.monotonic() - started)
        child['returncode'] = p.returncode
        stdout.seek(0)
        raw = stdout.read()
        require(stderr.tell() == 0, 'unexpected stderr')
        if expected is None:
            require(p.returncode == 0, f'native exit {p.returncode}')
        else:
            require(p.returncode == -signal.SIGKILL and not raw, 'unexpected early output or exit')
        return raw, child, captured


def verify(path, corpus, manifest='calgary.sha256', inner=None):
    started = time.monotonic()
    me = resource.getrusage(resource.RUSAGE_SELF)
    files, target = reference(corpus, manifest)
    expected = Path(inner).read_bytes() if inner is not None else None
    elf = Path(path).read_bytes()
    result = dict(mode='native' if expected is None else 'handoff_only',
                  size=len(elf), elf=sha(elf), reference=TARGET, files=files)
    with tempfile.TemporaryDirectory() as folder:
        td = Path(folder)
        exe = td / 'candidate'
        exe.write_bytes(elf)
        exe.chmod(0o700)
        out, result['replay'], capture = run_child(td, expected)
        require(list(td.iterdir()) == [exe] and exe.read_bytes() == elf,
                'working directory changed')
    if expected is None:
        require(len(out) == len(target), 'truncated or trailing bytes')
        for rec in files:
            i, n = rec['offset'], rec['size']
            block = out[i:i+n]
            require(block == target[i:i+n] and sha(block) == rec['sha256'],
                    'mismatch in ' + rec['name'])
        require(out == target, 'output differs')
        result.update(bytes=len(out), output=sha(out), exact=True)
    else:
        result.update(handoff=capture, exact=None)
    end = resource.getrusage(resource.RUSAGE_SELF)
    child = result['replay']
    user = end.ru_utime - me.ru_utime + child['user_s']
    system = end.ru_stime - me.ru_stime + child['system_s']
    result['total'] = dict(user_s=user, system_s=system, cpu_s=user+system,
                           wall_s=time.monotonic()-started,
                           parent_peak_kib=end.ru_maxrss, child_peak_kib=child['peak_kib'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable')
    parser.add_argument('corpus')
    parser.add_argument('--manifest', default='calgary.sha256')
    parser.add_argument('--inner', help='compare post-exec image only, without full replay')
    parser.add_argument('--out')
    a = parser.parse_args()
    print('Checking handoff' if a.inner else 'Running full replay', file=sys.stderr, flush=True)
    result = verify(a.executable, a.corpus, a.manifest, a.inner)
    text = json.dumps(result, indent=2) + '\n'
    if a.out:
        Path(a.out).write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
