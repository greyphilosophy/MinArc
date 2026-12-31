"""Run a trusted Calgary executable in a fresh directory and validate all bytes."""
from pathlib import Path
import tempfile
import subprocess as sp
from .search import clock, elapsed, require, sha, target, write
import sys

def replay(exe,corpus,dest):
    begin=clock()
    raw,manifest=target(corpus)
    with tempfile.TemporaryDirectory() as w:
        path=Path(w)/'winner'
        data=exe.read_bytes()
        path.write_bytes(data)
        path.chmod(0o700)
        t=clock()
        decoded=sp.check_output(['./winner'],cwd=w,env={},stdin=sp.DEVNULL)
        native=elapsed(t)
        require(decoded==raw and list(Path(w).iterdir())==[path],'Calgary replay')
        write(dest,dict(elf=sha(data),size=len(data),output=sha(decoded),
                        manifest=manifest,native=native,total=elapsed(begin)))

if __name__=='__main__':
    replay(*map(Path,sys.argv[1:]))
