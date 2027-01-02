"""Price complete x86-64 images against the Calgary split control."""
import hashlib
import json
import subprocess as sp
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .report import audit, diagnostic

HERE = Path(__file__).resolve().parent
MODES = dict(base=(), context=('ORDER=2',), residual=('ERROR=1',),
             calibration=('PRIOR=2',), learning=('LIMIT=32',),
             representation=('DELTA=1',))
DEFAULTS = dict(ORDER=1, ERROR=0, PRIOR=1, LIMIT=4096, DELTA=0)


def verify(path, raw):
    with tempfile.TemporaryDirectory() as empty:
        out = sp.check_output([path], cwd=empty, stdin=sp.DEVNULL, env={})
        if out != raw:
            raise ValueError('recovery failed')


def probe(job):
    name, raw, mode = job
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        opts = dict(DEFAULTS, SIZE=len(raw))
        opts.update(arg.split('=') for arg in MODES[mode])
        cc = ['gcc', '-Os', HERE/'probe.c', *[f'-D{k}={v}' for k,v in opts.items()]]
        sp.check_call(cc+['-DENCODE', '-o', 'encode'], cwd=d)
        stream = sp.check_output([d/'encode'], input=raw, cwd=d)
        (d/'stream').write_bytes(stream)
        sp.check_call(cc+['-nostdlib', '-static', '-s', '-fno-asynchronous-unwind-tables',
                          '-Wl,--build-id=none,-z,noseparate-code', '-o', 'reader'], cwd=d)
        verify(d/'reader', raw)
        return name, mode, [(d/'reader').stat().st_size, len(stream)]


TRACE = 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379'
JOINT = '8d4f61e8584abcff91805bdccd0ca3a2d6134ca11a56fc24a85aab2a703c32e8'


def replay(work):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'trace'
        sp.check_call(['g++', '-O3', '-I', work, HERE/'trace.cpp', '-o', exe])
        data = (work/'forecast').read_bytes()
        if hashlib.sha256(data).hexdigest() != TRACE:
            raise ValueError('unexpected forecast')
        return sp.check_output([exe], input=data).decode()


def main(cal, joint, work):
    files = {}
    for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines():
        digest, name = line.split()
        raw = (Path(cal)/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        files[name] = raw
    files['all'] = b''.join(files.values())
    results = {name: {} for name in files}
    with ThreadPoolExecutor(3) as pool:
        jobs = [(n,b,m) for n,b in files.items() for m in MODES]
        for name, mode, row in pool.map(probe, jobs):
            results[name][mode] = row
    for name, raw in files.items():
        results[name]['table'] = diagnostic(raw)
    image = Path(joint).read_bytes()
    if hashlib.sha256(image).hexdigest() != JOINT:
        raise ValueError('unexpected joint candidate')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'joint'
        path.write_bytes(image)
        path.chmod(0o700)
        verify(path, files['all'])
    results['all']['shared'] = len(image)
    if results != json.loads((HERE/'ledger.json').read_text()):
        raise ValueError('ledger mismatch')
    if replay(Path(work)) != (HERE/'trace.txt').read_text():
        raise ValueError('trace mismatch')
    audit()


def search(path):
    raw = Path(path).read_bytes()
    if not 0 < len(raw) < 2**31:
        raise ValueError('expected a nonempty file smaller than 2 GiB')
    rows = {}
    for mode in MODES:
        _, _, rows[mode] = probe(('input', raw, mode))
    winner = min(rows, key=lambda k: rows[k][0])
    print(json.dumps(dict(prices=rows, winner=winner,
                          saved_vs_base=rows['base'][0]-rows[winner][0],
                          outside_menu='unknown'), indent=2))


if __name__ == '__main__':
    if sys.argv[1:2] == ["axes"]:
        from .axes import main as axes_main
        sys.exit(axes_main(sys.argv[2:]))
    if sys.argv[1:2] == ["width"]:
        from .width import main as width_main
        sys.exit(width_main(sys.argv[2:]))
    if sys.argv[1:2] == ["recurrent"]:
        from .recurrent import main as recurrent_main
        sys.exit(recurrent_main(sys.argv[2:]))
    if sys.argv[1:2] == ["neural"]:
        from .neural import main as neural_main
        sys.exit(neural_main(sys.argv[2:]))
    if len(sys.argv) == 1:
        audit()
    elif len(sys.argv) == 3 and sys.argv[1] == 'search':
        search(sys.argv[2])
    elif len(sys.argv) == 4:
        main(*sys.argv[1:])
    else:
        sys.exit('optimality [axes | width | recurrent | neural FILE --target BYTES | search FILE | CAL JOINT_ELF FORECAST_DIRECTORY]')
