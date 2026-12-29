"""Independent forward cost check and wire inspection for OCSW packets."""
import argparse
from collections import Counter
import json
from pathlib import Path


def require(test, message):
    if not test:
        raise ValueError(message)


def minimum(rows):
    """For each predictor, keep the cheapest prefix ending in it."""
    prior = [v+4 for v in rows[0]]  # two tag bits, two closing bits
    for row in rows[1:]:
        prior = [v+2+min(prior[j]+(1 if j == i else 3) for j in range(4))
                 for i,v in enumerate(row)]
    return min(prior)


def inspect_packet(pkt, log):
    require(pkt[:4] == b'OCSW', 'expected native switch packet')
    n = int.from_bytes(pkt[4:8],'little')
    header = 27 + (n+32767)//32768
    widths = [64,256,1024,4096,16384]
    selected = widths[pkt[header-1]]
    groups = {width: [] for width in widths}
    fixed = None
    for line in log.splitlines():
        if line.startswith('row '):
            w,*row = map(int,line.split()[1:])
            require(len(row)==4 and min(row)>=0,'invalid costs')
            groups[w].append(row)
        if line.startswith('fixed '):
            fixed = list(map(int,line.split()[1:]))
    prices = {}
    for w,rows in groups.items():
        require(len(rows)==(n+w-1)//w,'wrong region count')
        bits = minimum(rows)
        prices[w] = dict(regions=len(rows),bits=bits,packet_bytes=header+(bits+39)//8)
    require(len(pkt)==min(x['packet_bytes'] for x in prices.values()),'suboptimal packet')
    # Read actual selectors. Skip each interval using its measured renormalization count.
    pos = 8*header
    def take(count):
        nonlocal pos
        v = 0
        for _ in range(count):
            v = v*2 + ((pkt[pos//8] >> (7-pos%8)) & 1)
            pos += 1
        return v
    last = None
    changes = tags = payload = 0
    choices = Counter()
    for row in groups[selected]:
        start = pos
        if last is None:
            last = take(2)
        elif take(1):
            new = take(2)
            require(new != last,'redundant switch')
            last = new
            changes += 1
        tags += pos-start
        payload += row[last]
        choices[last] += 1
        pos += row[last]+2
    require(pos-8*header==prices[selected]['bits'],'selector schedule exceeds optimum')
    padding = 8*len(pkt)-pos-32
    require(0<=padding<8 and take(32+padding)==0,'wrong guard or padding')
    return dict(grids=prices,width=selected,changes=changes,regions_by_id=[choices[i] for i in range(4)],
                header_bytes=header,selector_bits=tags,renormalization_bits=payload,
                termination_bits=2*len(groups[selected]),guard_bits=32,padding_bits=padding,
                fixed_confidence_stream_bytes=fixed)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('packet',type=Path)
    cli.add_argument('log',type=Path)
    a = cli.parse_args()
    print(json.dumps(inspect_packet(a.packet.read_bytes(),a.log.read_text()),indent=2))
