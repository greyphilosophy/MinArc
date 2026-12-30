"""Assemble timed offers, audit exact outputs and ship source-inclusive controls."""
from pathlib import Path
import json
import subprocess
import sys

from calgary_outcomes import table,sha
from . import layout
from .bench_layout import files,spec,KEYS,meter,elapsed

BASE = 'e86bcc5bcdf86428e88117b4496fe759a029f0f1'
REPO = Path(__file__).resolve().parents[1]


def assemble(entries,root):
    start = meter()
    data = (root/'input').read_bytes()
    layout.check(data==b''.join(x for _,x in entries))
    plan = spec(entries)
    (root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    wires = layout.programs(layout.generate(plan),len(data))
    def evaluate(wire):
        key = KEYS[wires.index(wire)]
        member = (root/key).read_bytes()
        return member,dict(name=key,member=len(member))
    out,report = layout.upgrade(data,(root/'base').read_bytes(),plan,evaluate)
    (root/'trial').write_bytes(out)
    report['assembly'] = elapsed(start)
    (root/'assembly.json').write_text(json.dumps(report))


def package(entries,root,name,zpaq):
    start = meter()
    w = root/(name+'-package')
    w.mkdir()
    src = w/'source'
    src.mkdir()
    build = '''set -eu
g++ -O3 -std=c++17 -fopenmp -s core/outcome/main.cpp -lz -o core/outcomes
python3 restore.py
'''
    extract = '''from pathlib import Path
from calgary_outcomes import unpack
for name,data in unpack(Path('d').read_bytes()):
    with open(name,'xb') as f:
        f.write(data)
'''
    stream = (root/name).read_bytes()
    archive = table(entries)+stream
    (src/'d').write_bytes(archive)
    (src/'r').write_text(build)
    (src/'restore.py').write_text(extract)
    sources = ['LICENSE','minarc.py','bank_codec.py','calgary_outcomes.py','switch_audit.py',
               'core/codec.h','core/outcome/main.cpp']
    sources += ['core/outcome/'+p.name for p in (REPO/'core/outcome').glob('*.h')]
    sources += ['optimization/'+p+'.py' for p in ('__init__','sets','targets','bitpack','transforms')]
    if name=='trial':
        sources.append('optimization/layout.py')
    for path in sources:
        dest = src/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        content = (REPO/path).read_bytes() if name=='trial' else subprocess.check_output(
            ['git','show',BASE+':'+path],cwd=REPO)
        # Let the native CLI timing receipt reach the measurement harness.
        if path=='calgary_outcomes.py':
            content = content.replace(b', stdout=subprocess.DEVNULL',b'')
        dest.write_bytes(content)
    z = w/'general.zpaq'
    subprocess.run([zpaq,'a',z,*sorted(p.name for p in src.iterdir()),'-method','50',
                    '-threads','1'],cwd=src,check=True)
    creation = elapsed(start)
    start = meter()
    check = w/'check'
    check.mkdir()
    subprocess.run([zpaq,'x',z,'-threads','1'],cwd=check,check=True)
    for p in ('d','r','restore.py',*sources):
        layout.check((check/p).read_bytes()==(src/p).read_bytes())
    extraction = elapsed(start)
    start = meter()
    proc = subprocess.run(['bash','r'],cwd=check,check=True,stdout=subprocess.PIPE)
    decoder = json.loads(proc.stdout)
    layout.check(decoder['output_sha256']==sha(b''.join(x for _,x in entries)).hex())
    recovery = elapsed(start)
    layout.check(files(check)==entries)
    report = dict(archive_bytes=len(archive),archive_sha256=sha(archive).hex(),
                  package_bytes=z.stat().st_size,package_sha256=sha(z.read_bytes()).hex(),
                  package_overhead=z.stat().st_size-len(archive),exact_files=len(entries),
                  creation=creation,extraction=extraction,compile_and_restore=recovery,decoder=decoder)
    (w/'report.json').write_text(json.dumps(report))


if __name__=='__main__':
    action,folder,work,*args = sys.argv[1:]
    entries = files(Path(folder))
    root = Path(work).resolve()
    if action=='assemble':
        assemble(entries,root)
    elif action in ('base','trial'):
        package(entries,root,action,Path(args[0]).resolve())
    else:
        raise ValueError('unknown action')
