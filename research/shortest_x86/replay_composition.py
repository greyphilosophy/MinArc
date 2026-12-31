"""Measure complete native decompression, checking all fourteen files."""
from pathlib import Path
import json, subprocess, sys
from certify_composition import verify_output, clock, elapsed, sfx

WINNER = '1f70139938a24aefd2c3edd36e392e9b505b223abe17147f248ebebd26476b13'

def replay(executable, corpus):
    t = clock()
    expected = corpus.read_bytes()
    verify_output(expected)
    if sfx.sha(executable.read_bytes())!=WINNER:
        raise ValueError('wrong executable')
    start = clock()
    raw = subprocess.check_output([executable.resolve()])
    native = elapsed(start)
    verify_output(raw)
    if raw!=expected:
        raise ValueError('corpus mismatch')
    return dict(winner=WINNER,output=sfx.sha(raw),size=len(raw),files=14,
                native=native,including_checks=elapsed(t))

if __name__=='__main__':
    print(json.dumps(replay(*map(Path,sys.argv[1:])),indent=2))
