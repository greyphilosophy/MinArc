"""Reproduce the staged General comparison and package replays sequentially."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from optimization.bench_layout import KEYS,files
from optimization.layout_audit import assemble,package
from optimization.layout_report import summary


def main(folder,dest,zpaq):
    entries = files(folder)
    dest.mkdir()
    source = dest/'input'
    source.write_bytes(b''.join(x for _,x in entries))
    with (dest/'base.json').open('wb') as stdout:
        subprocess.run([sys.executable,ROOT/'minarc.py','compress',source,dest/'base',
                        '--bank','--sets','-j','1'],stdout=stdout,check=True)
    for k in KEYS:
        subprocess.run([sys.executable,'-m','optimization.bench_layout',k,folder,dest],
                       check=True,cwd=ROOT)
    assemble(entries,dest)
    for name in ('trial','base'):
        package(entries,dest,name,zpaq)
    report = summary(dest,entries)
    (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: expansion_benchmark.py originals new-directory /path/to/zpaq')
    main(*(Path(s).resolve() for s in sys.argv[1:]))
