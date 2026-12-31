"""Price rule, selector, arithmetic, termination and framing bits in an OCRA Calgary file."""
import json
import re
from collections import Counter
from pathlib import Path
import sys


def audit(blob, trace, encoder_log):
    if blob[:4] != b'MFD1' or blob[143:147] != b'MNAA' or blob[231:235] != b'OCRA':
        raise ValueError('expected the Calgary alphabet winner')
    pkt = blob[231:]
    n = int.from_bytes(pkt[4:8], 'little')
    header = 27 + (n+32767)//32768
    bits = ''.join(f'{x:08b}' for x in pkt[header:])
    counts = Counter()
    schedules = []

    def trie(depth):
        if depth:
            flag = int(next(it)+next(it), 2)
            if flag:
                if flag != 3:
                    counts['unary_nodes'] += 1
                else:
                    counts['fork_nodes'] += 1
                for _ in range(flag.bit_count()):
                    trie(depth-1)

    def visit(size):
        if next(it)=='0':
            counts['free_leaves'] += 1
        elif next(it)=='0':
            assert size >= 128
            counts['time_splits'] += 1
            visit(size//2)
            visit(size-size//2)
        elif next(it)=='0':
            counts['preset_'+next(it)+next(it)+next(it)] += 1
        else:
            counts['custom_leaves'] += 1
            trie(8)

    lines = trace.splitlines()
    for line in lines[:-1]:
        name, offset, first, last = line.split()
        offset, first, last = map(int,(offset,first,last))
        assert name=='rules' and offset==len(schedules)*16384
        desc = bits[first:last]
        it = iter(desc)
        size = min(16384,n-offset)
        visit(size)
        assert next(it,None) is None
        schedules.append((size,desc))
    label, implied, _, end = lines[-1].split()
    end = int(end)
    assert label=='implied' and len(schedules)==(n+16383)//16384
    assert 32<=len(bits)-end<=39 and '1' not in bits[end:]
    match = re.search(r'switch width=16384 bits=(\d+) tags=(\d+) [^\n]*\nalphabet rules=(\d+) active=(\d+) rows=(\d+)',encoder_log)
    if not match:
        raise ValueError("missing encoder costs, use MINARC_VERBOSE=1")
    measured, tags, rules, active, rows = map(int, match.groups())
    assert measured==end and rows==len(schedules)
    assert rules==sum(len(code) for _,code in schedules)
    assert active==sum(code!='0' for _,code in schedules)
    costs = dict(directory=143*8, archive_header=48*8, frame=40*8,
                 native_header=header*8, predictor_selectors=tags, alphabet_rules=rules,
                 arithmetic=end-tags-rules-2*rows, termination=2*rows,
                 guard=32, padding=len(bits)-end-32)
    assert sum(costs.values())==len(blob)*8
    return dict(archive_bytes=len(blob),cost_bits=costs,counts=counts, implied=int(implied), regions=len(schedules),
                active=sum(d!='0' for _,d in schedules), rules=sum(len(d) for _,d in schedules),
                end=end, padding=len(bits)-end-32, header=header), schedules


if __name__=='__main__':
    blob, log, encoder, target = map(Path,sys.argv[1:])
    result, schedules = audit(blob.read_bytes(),log.read_text(),encoder.read_text())
    target.write_text(''.join(f'{n} {d}\n' for n,d in schedules))
    print(json.dumps(result,indent=2))
