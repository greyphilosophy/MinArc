"""Rebuild the cheapest joint schedule from pinned inputs, replay all files."""
import json
import resource
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import audit, project, universe
from .bank import r


def select():
    _,digest,_=min(audit.candidates())
    for name in ('annealed','compact'):
        grid=audit.read(name)
        for idx,row in enumerate(grid['rows']):
            if row['sha']==digest:
                return name,idx,row,False,False
    for row in audit.read('cross')['rows']:
        if row['sha']==digest:
            return row['schedule'],row['index'],row,row['main']==496311,row['transpose']
    raise ValueError('minimum outside the schedule family')


def verify(w,folder,forecast,corpus,native=False):
    start=r.clock()
    name,index,row,proj,tr=select()
    grid=audit.read(name)
    control=folder/f'{index}.run'
    r.check(r.sha256(control.read_bytes()).hexdigest()==grid['rows'][index]['sha'])
    spans=grid['trials'][index][1]
    manifest=(r.X.parent/'calgary.sha256').read_text().splitlines()
    files={line.split()[1]:(corpus/line.split()[1]).read_bytes() for line in manifest}
    universe.verify_output(files)
    target=b''.join(files.values())
    r.check(r.sha256(target).hexdigest()==universe.TARGET)
    elf,meta=project.build(w,spans,control,row,proj,tr)
    r.check(meta['sha']==row['sha'])
    path=w/'winner.run'
    path.write_bytes(elf)
    path.chmod(0o700)
    if not native:
        digest=project.TRACE if proj else audit.read('prices')['rows'][0]['trace']
        if forecast.resolve()!=(w/'forecast').resolve():
            shutil.copy(forecast,w/'forecast')
        r.check(r.sha256((w/'forecast').read_bytes()).hexdigest()==digest)
        inner,src,payload=project.build(w,spans,control,row,proj,tr,True)
        r.check(inner==r.handoff(elf))
        r.image(w,src,payload,True)
        path=w/'image'
    with tempfile.TemporaryDirectory() as td:
        run=subprocess.run([path.resolve()],cwd=td,stdin=subprocess.DEVNULL,
                           env={},capture_output=True)
    receipt=dict(native=native,sha=meta['sha'],status=run.returncode,
                 output=r.sha256(run.stdout).hexdigest(),size=len(run.stdout),
                 exact=not run.returncode and run.stdout==target and not run.stderr,
                 peak=resource.getrusage(-1).ru_maxrss,cost=r.elapsed(start))
    (w/('native.json' if native else 'cached.json')).write_text(
        json.dumps(receipt,indent=2)+'\n')
    print(receipt,flush=True)
    r.check(receipt['exact'])


if __name__=='__main__':
    verify(*(Path(x).resolve() for x in sys.argv[1:5]),native=sys.argv[5:]==['native'])
