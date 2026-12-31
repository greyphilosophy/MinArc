"""Compute restricted packet bounds. No candidate executables are run."""
import argparse
import json
from pathlib import Path
import struct
import tempfile
from grammar_search import definitions
from object_search import region
from discover import encode

from compact_check import check
from search import HERE, calgary, digest


def packet_floor(bits):
    if type(bits) is not int or bits < 0:
        raise ValueError('invalid bit count')
    return max(4, (bits // 2840 + 7) // 8)


def count_packet(data, trace):
    """Replay the inclusive interval alone, independent of packet and model code."""
    if len(trace) != 16 * len(data):
        raise ValueError('trace length')
    high = 0xffffffff
    low = 0
    reads = 4
    probs = struct.iter_unpack('<H', trace)
    for byte in data:
        for shift in range(7,-1,-1):
            p, = next(probs)
            if not 1 <= p <= 4095:
                raise ValueError('probability')
            mid = low + ((high-low)//4096)*(4096-p)
            if (byte >> shift) & 1:
                low = mid+1
            else:
                high = mid
            while low >> 24 == high >> 24:
                low = (low & 0xffffff)*256
                high = (high & 0xffffff)*256+255
                reads += 1
    return reads


def bounds(data, trace, ledger):
    check(ledger)
    case = ledger['cases'][3]
    if digest(data) != ledger['target'] or digest(trace) != case['trace_sha']:
        raise ValueError('wrong corpus or augmented trace')
    packet = count_packet(data, trace)
    floor = packet_floor(8*len(data))
    row = case['rows'][1]
    if packet != row['packet'] or packet < floor or row['headers'] != 232:
        raise ValueError('inconsistent packet or layout')
    # Both restricted families require disjoint headers and a contiguous
    # in-file arithmetic packet, without implicit padding or shared bytes.
    return dict(target=ledger['target'], trace=case['trace_sha'], bits=8*len(data),
                fixed_length_range_packet_floor=floor, fixed_trace_packet_floor=packet,
                fixed_trace_with_headers_floor=packet+232,
                recorded_reader_bytes=row['bytes'],
                fixed_trace_gap=row['bytes']-packet-232)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('calgary',type=Path)
    p.add_argument('trace',type=Path,nargs='?')
    args=p.parse_args()
    ledger=json.loads((HERE/'compact.json').read_text())
    data=calgary(args.calgary)
    if args.trace:
        trace=args.trace.read_bytes()
    else:
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            encode(folder,data,definitions((1,1),*region(data))+['-DTRACE'])
            trace=(folder/'trace').read_bytes()
    print(json.dumps(bounds(data,trace,ledger),indent=2))
