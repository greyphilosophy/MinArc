"""Execute only the pinned cost winner, with no trace or external input."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import json
import resource
import sys
from . import universe, audit
from .bank import r


def verify(path, corpus, receipt):
    size,digest,_=min(audit.candidates())
    verify_pinned(path, corpus, receipt, size, digest)


def verify_pinned(path, corpus, receipt, size, digest):
    start=r.clock()
    data=path.read_bytes()
    r.check(len(data)==size and hashlib.sha256(data).hexdigest()==digest)
    manifest=(r.X.parent/'calgary.sha256').read_text().splitlines()
    files={line.split()[1]:(corpus/line.split()[1]).read_bytes() for line in manifest}
    universe.verify_output(files)
    target=b''.join(files.values())
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'winner'
        exe.write_bytes(data)
        exe.chmod(0o700)
        run=subprocess.run([exe],cwd=td,env={},stdin=subprocess.DEVNULL,capture_output=True)
    report=dict(native=True,sha=digest,status=run.returncode,
                size=len(run.stdout),output=hashlib.sha256(run.stdout).hexdigest(),
                exact=run.returncode==0 and not run.stderr and run.stdout==target,
                cost=r.elapsed(start),peak=resource.getrusage(-1).ru_maxrss)
    receipt.write_text(json.dumps(report,indent=2)+'\n')
    print(report)
    r.check(report['exact'])


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
