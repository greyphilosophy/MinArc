"""Verify the framing and cost of a predictor-derived Calgary packet."""
import json
import re
import sys
from collections import Counter
from pathlib import Path


def audit(pkt, log, trace):
    assert pkt[:4] == b'OCPD'
    n = int.from_bytes(pkt[4:8], 'little')
    header = 27 + (n+32767)//32768
    assert pkt[header-1] == 4 and n == 3141622
    bits = ''.join(f'{c:08b}' for c in pkt[header:])
    match = re.search(r'predictor-derived packet\nswitch width=16384 bits=(\d+) tags=(\d+) [^\n]*\nalphabet rules=(\d+) active=(\d+) rows=(\d+)',log)
    end, tags, combined, _, rows = map(int, match.groups())
    lines = [l for l in trace.splitlines() if l.startswith(('derived ','rules ','hard ','implied '))]
    assert len(lines) == rows*2+2 and rows == (n+16383)//16384
    counts = Counter()
    schedules = []
    hard_cost = tree_cost = 0

    def visit(size):
        if next(it)=='0':
            counts['pass_leaves'] += 1
        elif next(it)=='1':
            counts['support_'+next(it)+next(it)] += 1
        else:
            assert size>=128
            counts['splits'] += 1
            visit(size//2)
            visit(size-size//2)

    for j in range(rows):
        name, pos, first, mid = lines[2*j].split()
        kind, other, start, last = lines[2*j+1].split()
        assert name=='derived' and kind=='rules' and pos==other and int(pos)==16384*j
        assert mid==start
        first,mid,last=map(int,(first,mid,last))
        assert first<mid<last<=end
        size=min(16384,n-int(pos))
        counts['soft_regions'] += int(bits[first])
        counts['hard_regions'] += int(bits[first+1])
        hard_cost+=mid-first-1
        tree_cost+=last-mid
        it=iter(bits[first+1:mid])
        visit(size)
        assert next(it,None) is None
        schedules.append(f'{size} {bits[first:last]}\n')
    assert hard_cost+tree_cost+rows==combined
    _, hard, _, adjusted=lines[-2].split()
    _, implied, _, stop=lines[-1].split()
    assert int(stop)==end and 32<=len(bits)-end<=39 and '1' not in bits[end:]
    cost=dict(folder=143*8,header=48*8,frame=40*8,native_header=header*8,
              selectors=tags,soft_flags=rows,history_rules=hard_cost,recursive_rules=tree_cost,
              arithmetic=end-tags-combined-2*rows,termination=2*rows,guard=32,padding=len(bits)-end-32)
    assert sum(cost.values())==(len(pkt)+231)*8
    return dict(bytes=len(pkt)+231,regions=rows,counts=counts,history_forced=int(hard),
                adjusted_before_static_rules=int(adjusted),implied_total=int(implied),bits=cost), schedules


if __name__=='__main__':
    packet, encoder, trace, output = map(Path,sys.argv[1:])
    summary, schedules=audit(packet.read_bytes(),encoder.read_text(),trace.read_text())
    output.write_text(''.join(schedules))
    print(json.dumps(summary,indent=2))
