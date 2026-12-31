"""Compare native inner ELF bytes for all six layouts and a replayed reference."""
import argparse
import json
from pathlib import Path
import resource
import sys

from search import HERE, CUTS, calgary, clock, digest, elapsed, layout
from audit import require

sys.path.insert(0,str(HERE.parent/'classes'))
from transform_classes import handoff

REFERENCE = '3c884a51b8c2975df7ae4877b38f8524ca3b1f0bfc3652eac42f5a650d7ee393'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('reference','control','calgary'):
        parser.add_argument(arg,type=Path)
    args = parser.parse_args()
    start = clock()
    reference = args.reference.read_bytes()
    control = args.control.read_bytes()
    prior = json.loads((HERE/'reference.json').read_text())
    require(digest(reference)==REFERENCE==prior['elf'], 'reference')
    require(prior['output']==digest(calgary(args.calgary)) and prior['bytes']==3141622,
            'reference output')
    inner = handoff(reference)
    rows = []
    for cut in CUTS:
        blob = layout(control,cut)
        require(handoff(blob)==inner,'inner ELF differs')
        rows.append(dict(cut=cut,sha=digest(blob)))
    print(json.dumps(dict(reference=REFERENCE,inner=digest(inner),size=len(inner),rows=rows,
                          total=elapsed(start),peak_child_KiB=resource.getrusage(-1).ru_maxrss),
                     indent=2))


if __name__ == '__main__':
    main()
