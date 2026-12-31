"""Resume only the hash-pinned winner after an interrupted full decode."""
from pathlib import Path
import argparse
import json
import resource
import subprocess as sp
import tempfile

from search import calgary, clock, digest, elapsed
from audit import check_layouts, require


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['calgary','folder','control']:
        p.add_argument(name,type=Path)
    args = p.parse_args()
    begin = clock()
    report = json.loads((args.folder/'result.json').read_text())
    check_layouts(args.control.read_bytes(), report)
    data = calgary(args.calgary)
    image = (args.folder/'winner.run').read_bytes()
    require(digest(image)==report['winner'] and digest(data)==report['target'], 'hash')
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d)/'winner'
        exe.write_bytes(image)
        exe.chmod(0o700)
        start = clock()
        with sp.Popen(['./winner'],cwd=d,env={},stdin=sp.DEVNULL,
                      stdout=sp.PIPE,stderr=sp.PIPE) as child:
            while True:
                try:
                    out,err = child.communicate(timeout=90)
                    break
                except sp.TimeoutExpired:
                    status = Path(f'/proc/{child.pid}/status')
                    if status.exists():
                        print([s for s in status.read_text().splitlines()
                               if s.startswith(('VmRSS','VmHWM'))],flush=True)
        native = elapsed(start)
    ok = child.returncode==0 and out==data and not err
    result = dict(winner=digest(image), output=digest(out), bytes=len(out),
                  status=child.returncode, exact=ok, native=native, total=elapsed(begin),
                  peak_KiB=resource.getrusage(-1).ru_maxrss)
    print(json.dumps(result),flush=True)
    path = args.folder/('replay.json' if ok else 'interrupted.json')
    path.write_text(json.dumps(result,indent=2)+'\n')
    require(ok,'replay failure')


if __name__ == '__main__':
    main()
