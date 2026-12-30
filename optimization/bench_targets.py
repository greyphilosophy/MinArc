"""Reproduce the target-family comparison on the canonical Calgary corpus."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import process_time
import json
import platform
import subprocess
import sys

import minarc
from calgary_outcomes import CORPUS, sha, table
from . import targets as t
from .test_targets import prices

OPTIONS = ['-j','1','--bank','--splice','--reconstruct','--frontier','2']
FRAME = minarc.HEADER.size + minarc.FRAME.size


def check(ok):
    if not ok:
        raise ValueError('Calgary target audit failed')


def files(folder):
    manifest = Path(minarc.__file__).parent/'research/calgary.sha256'
    entries = []
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        x = (folder/name).read_bytes()
        check(sha(x).hex() == digest)
        entries.append((name,x))
    entries.sort()
    check(len(entries)==14 and sha(b''.join(x for _,x in entries)).hex()==CORPUS)
    return entries


def raw_audit(x):
    stats = Counter()
    start = process_time()
    plan = t.plan(x,stats)
    encoded = t.serialize(x,plan)
    mid = process_time()
    recovered = t.decode(encoded,len(x))
    end = process_time()
    check(recovered==x)
    return dict(member_bytes=len(encoded), member_sha256=sha(encoded).hex(),
                macro=list(plan[1] or b''), search_and_encode_cpu_s=round(mid-start,4),
                decode_cpu_s=round(end-mid,4), recovered_sha256=sha(recovered).hex(), stats=stats)


def summarize(root, entries, raw):
    directory = table(entries)
    data = b''.join(x for _,x in entries)
    check(len(directory)==143 and (root/'input').read_bytes()==data)
    report = dict(python=platform.python_version(), machine=platform.machine(),
                  directory_bytes=len(directory), options=OPTIONS, raw_audit=raw)
    for name in ('base','trial'):
        stream = (root/name).read_bytes()
        enc = json.loads((root/(name+'.json')).read_text())
        dec = json.loads((root/(name+'out.json')).read_text())
        check(enc['output_sha256']==sha(stream).hex() and dec['output_sha256']==CORPUS)
        with (root/(name+'out')).open('rb') as f:
            for _,x in entries:
                check(f.read(len(x))==x)
            check(not f.read())
        archive = directory+stream
        report[name] = dict(encode=enc,decode=dec,archive_bytes=len(archive),
                            archive_sha256=sha(archive).hex(), exact_files=len(entries))
    before = (root/'base').read_bytes()[FRAME:]
    after = (root/'trial').read_bytes()[FRAME:]
    check(before[:4]==b'OCSW' and t.decode(after,len(data))==before)
    check(raw['member_bytes']+FRAME==report['trial']['encode']['targets']['raw_bytes'])
    guide = before[25:25+(len(data)+32767)//32768]
    options = sorted((c+2+int(len(p)==2),list(p),t.LABEL[k]) for p,k,c in prices(guide))
    best = options[0][0]
    check(after[best:]==before[:25]+before[25+len(guide):])
    check(after[:best]==t.serialize(guide,t.plan(guide,Counter()),True))
    report['guidance'] = dict(original=len(guide), packet=best,
        paths=len(t.PROGRAMS), families=len(t.LABEL), eligible=len(options),
        minima=[o for o in options if o[0]==best],
        best_unsplit=min(c for c,p,k in options if k=='weight'),
        identity_unsplit=4+len(t.rank_shell(guide)),
        halves=[dict(ones=t.weight(y),rank_bytes=len(t.rank_shell(y))-2)
                for y in (guide[:len(guide)//2],guide[len(guide)//2:])],
        restored_member_sha256=sha(before).hex())
    return report


def main(folder):
    entries = files(folder)
    with TemporaryDirectory() as td:
        root = Path(td)
        src = root/'input'
        src.write_bytes(b''.join(x for _,x in entries))
        for name,extra in [('base',[]),('trial',['--targets'])]:
            arc = root/name
            for job,args in [(name,['compress',src,arc,*OPTIONS,*extra]),
                             (name+'out',['decompress',arc,root/(name+'out'),'-j','1'])]:
                with (root/(job+'.json')).open('wb') as f:
                    subprocess.run([sys.executable,minarc.__file__,*args],stdout=f,check=True)
        print(json.dumps(summarize(root,entries,raw_audit(src.read_bytes())),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
