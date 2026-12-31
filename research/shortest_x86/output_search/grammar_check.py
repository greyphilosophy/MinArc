"""Check both promotion families and the full grammar incumbent."""
from sequence_check import check as checked_prices, HERE, require, digest
import json
from pathlib import Path
import sys


def check(r):
    control='fd663d55a395690692a3fdad39e2277dfdb9548f861f54044172dfcdc8296511'
    return checked_prices(r,control).replace("SequencePrice","GrammarPrice")


if __name__=='__main__':
    r=json.loads((HERE/'grammar.json').read_text())
    source=check(r)
    path=HERE/'GrammarPrice.lean'
    if '--write' in sys.argv:
        path.write_text(source)
    require(path.read_text()==source,'table')
    if '--image' in sys.argv:
        require(digest(Path(sys.argv[sys.argv.index('--image')+1]).read_bytes())==r['winner'],'hash')
