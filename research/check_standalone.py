"""Verify the standalone program's solid stdout and all fourteen members."""
import json,sys
from pathlib import Path
from hashlib import sha256
from research.check_dynamics import files, ROOT

if __name__=='__main__':
    if not __debug__: raise SystemExit('enable assertions')
    exe,raw,recovered=map(Path,sys.argv[1:])
    receipt=json.loads((ROOT/'evidence/learning-dynamics.json').read_text())
    assert sha256(exe.read_bytes()).hexdigest()==receipt['linked'][0]['sha']
    data=recovered.read_bytes()
    assert raw.read_bytes()==data
    assert files(data)==receipt['corpora']['Calgary']['files']
    print('Verified all 14 files and',len(data),'bytes')
