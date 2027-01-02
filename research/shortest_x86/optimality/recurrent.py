"""State and update bounds for the 569073-byte Calgary reader."""
import argparse
from collections import Counter
from itertools import accumulate
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
P = 65537
STEPS = [1,2,4,8,16,32,64,128,256,512,1024,2252812]
PINS = {
    'forecast': 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379',
    'adaptive_expert.h': '9ea4435634fcbeffaad50a66a52c20964d4a796552dd493cf2ddadc209f48758',
    'backoff.h': 'f71753421586e75ce792be9331e4bd6c66a576befcef9000f81e04e17569668a',
}


def residue(x):
    # Every finite binary32 is a dyadic rational, with invertible denominator.
    n,d = x.as_integer_ratio()
    return n * pow(d, -1, P) % P


def rank(rows):
    pivots = {}
    for row in rows:
        v = list(row)
        for i in range(len(v)):
            if not v[i]:
                continue
            if i not in pivots:
                inv = pow(v[i], -1, P)
                pivots[i] = [a*inv % P for a in v]
                break
            v = [(a-v[i]*b) % P for a,b in zip(v,pivots[i],strict=True)]
    return len(pivots)


def summarize(data):
    pos = 0
    states, previous, checkpoints = [], [[0]*64 for _ in range(256)], []
    last = previous
    speeds = []
    def vector():
        nonlocal pos
        pos += 256
        return [residue(x) for x in struct.unpack_from('<64f',data,pos-256)]
    for i in list(range(1,65)) + STEPS[7:]:
        if i<=64:
            states.append(vector())
        weights = [vector() for _ in range(256)]
        if i <= 64:
            step = [[(x-y)%P for x,y in zip(a,b)] for a,b in zip(weights,last)]
            speeds.append(rank(step))
            last = weights
        if i in STEPS:
            change = [[(x-y)%P for x,y in zip(a,b)] for a,b in zip(weights,previous)]
            checkpoints.append([i,rank(weights),rank(change)])
            previous = weights
    if rank(states) != 64:
        raise ValueError('state probes failed full rank check')
    distinct, separated = map(int,data[pos:].split())
    if not 0 < separated <= STEPS[-1] or not 0 < distinct <= STEPS[-1]:
        raise ValueError('invalid state count')
    return dict(snapshot_sha256=hashlib.sha256(data).hexdigest(), distinct=distinct,
                separated=separated, state_rank=64, checkpoints=checkpoints, byte_ranks=speeds)


def block_counts(trace):
    # Stop before the obj2 mode byte. No implied bits occur in these files.
    end = trace[2::4].index(11)
    outcomes = trace[3:4*end:4]
    hist = Counter(outcomes[i:i+32] for i in range(0,end-31,32))
    return [0]+list(accumulate(sorted(hist.values(),reverse=True)))


def payload_floor(cumulative, states):
    # A discount at level k requires a block contraction > 2^-k.
    # Charge those discounts to the most frequent blocks first.
    tails = []
    for k in range(1,33):
        cheap = ((states * 65538**32 << k)-1)//65536**32
        tails.append(cumulative[-1]-cumulative[min(cheap,len(cumulative)-1)])
    return tails


def stream_report(trace):
    counts = block_counts(trace)
    states = 1
    while True:
        tails = payload_floor(counts,states)
        if sum(tails) <= 8*492914:
            return dict(min_states=states, floor_at_min=(sum(tails)+7)//8,
                        blocks=counts[-1], distinct=len(counts)-1,
                        excluded_tails=payload_floor(counts,states-1))
        states += 1


def replay(work):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name,pin in PINS.items():
            data = (work/name).read_bytes()
            if hashlib.sha256(data).hexdigest()!=pin:
                raise ValueError(name)
            (root/name).write_bytes(data)
        subprocess.run(['g++','-std=c++17','-ffp-contract=off','-O3','-I',root,
                        HERE/'recurrent.cpp','-o',root/'probe'], check=True)
        with (root/'forecast').open('rb') as stream:
            rows = summarize(subprocess.check_output([root/'probe'], stdin=stream))
        rows['stream'] = stream_report((root/'forecast').read_bytes())
        return rows


def bounds(rows, bits, side, bypass, widths, speeds):
    if bits < 1 or min(side,bypass,*widths,*speeds)<0:
        raise ValueError('invalid architecture')
    # Comparisons use different objectives. Never add these floors.
    required = (rows['separated']-1).bit_length()
    state = (max(0,required-side)+bits-1)//bits
    head = max(0,max(r for _,r,_ in rows['checkpoints'])-bypass)
    speed = max(rows['byte_ranks'])
    return dict(behavior_bits=required, coordinates_for_behavior=state,
                probe_width=head, rank_per_byte_for_full_head=speed,
                widths=[dict(width=w, behavior_excluded=w<state,
                             probe_excluded=w<head) for w in widths],
                speeds=[dict(rank_per_byte=s, full_head_excluded=s<speed)
                        for s in speeds], stream_minimum_states=rows['stream']['min_states'],
                stream_bits=(rows['stream']['min_states']-1).bit_length(),
                unrestricted_archive='unknown')


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replay',type=Path,help='trusted reuse mask 3 build directory')
    p.add_argument('--bits',type=int,default=8,help='bits per coordinate')
    p.add_argument('--side',type=int,default=0,help='other mutable bits available to the predictor')
    p.add_argument('--bypass',type=int,default=0,help='independent extra linear score directions')
    p.add_argument('--widths',type=int,nargs='+',default=[16,32,48,64])
    p.add_argument('--speeds',type=int,nargs='+',default=[1,2,4,8])
    args = p.parse_args(argv)
    rows = json.loads((HERE/'recurrent.json').read_text())
    if args.replay and replay(args.replay)!=rows:
        raise ValueError('champion replay mismatch')
    print(json.dumps(bounds(rows,args.bits,args.side,args.bypass,args.widths,args.speeds),
                     indent=2))
