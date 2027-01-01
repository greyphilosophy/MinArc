"""Pin the word + distance build and verify stdout in an empty directory."""
from hashlib import sha256
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from .search import CORPUS
from ..sharing import run as r

PIN='30d7f4fea963663652f9b7421ec35acc2d40cf785493fcdc3c42dcfd4b72721e'


def verify(path,corpus):
    blob=path.read_bytes()
    target=corpus.read_bytes()
    if sha256(blob).hexdigest()!=PIN or sha256(target).hexdigest()!=CORPUS:
        raise ValueError('unrecognized reader or corpus')
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'reader'
        exe.write_bytes(blob)
        exe.chmod(0o700)
        start=r.clock()
        run=subprocess.run([exe],cwd=td,env={},stdin=subprocess.DEVNULL,capture_output=True,check=True)
        if run.stderr or run.stdout!=target:
            raise ValueError('standalone reconstruction mismatch')
        return dict(mode=3,sha=PIN,size=len(run.stdout),output=CORPUS,
                    cost=r.elapsed(start),peak_kib=resource.getrusage(-1).ru_maxrss)


if __name__=='__main__':
    print(json.dumps(verify(*(Path(s) for s in sys.argv[1:])),indent=2))
