"""Integer arithmetic coding. Both endpoints use the same serialized counts."""
from bisect import bisect_right
from itertools import accumulate
import struct
import zlib

TAG = b'\x05'
PREFIX = struct.Struct('<cII')
ROW = struct.Struct('<256H')
Q = 1 << 30
HALF = 2*Q


def cdf(weights):
    # Positive frequencies, even for outcomes never observed during training.
    return list(accumulate(weights, initial=0))


def code(rows, data=None, stream=None, size=None):
    """One interval update for encoding and decoding. E3 bits are deferred."""
    reading = data is None
    lo, hi = 0, 4*Q
    out = bytearray()
    prev = pending = 0
    if reading:
        if len(stream)<4:
            raise ValueError('short arithmetic stream')
        pos = 32
        value = int.from_bytes(stream[:4],'big')
    else:
        size = len(data)
        buf = used = 0

        def emit(bit, run):
            nonlocal buf, used
            buf = (buf<<1) | bit
            used += 1
            if used==8:
                out.append(buf)
                buf = used = 0
            while run:
                take = min(8-used,run)
                buf = (buf<<take) | ((1-bit)*((1<<take)-1))
                used += take
                run -= take
                if used==8:
                    out.append(buf)
                    buf = used = 0

    for i in range(size):
        row = rows[prev]
        total = row[-1]
        width = hi-lo
        if reading:
            slot = ((value-lo+1)*total-1)//width
            symbol = bisect_right(row,slot)-1
            out.append(symbol)
        else:
            symbol = data[i]
        hi = lo + width*row[symbol+1]//total
        lo += width*row[symbol]//total
        prev = symbol
        while True:
            if hi<=HALF:
                offset = 0
            elif lo>=HALF:
                offset = HALF
            elif lo>=Q and hi<=3*Q:
                offset = Q
            else:
                break
            lo = 2*(lo-offset)
            hi = 2*(hi-offset)
            if reading:
                if pos>=len(stream)*8:
                    raise ValueError('truncated arithmetic stream')
                value = 2*(value-offset)+((stream[pos//8]>>(7-pos%8))&1)
                pos += 1
            elif offset==Q:
                pending += 1
            else:
                emit(int(offset==HALF),pending)
                pending = 0
    if reading:
        if (pos+7)//8!=len(stream) or stream[-1]&((1<<(-pos%8))-1):
            raise ValueError('noncanonical stream length or padding')
    else:
        # Two termination bits and thirty zero bits fill the decoder lookahead.
        emit(int(lo>=Q),pending+1)
        if used:
            out.append(buf<<(8-used))
        # Any unused bits in the last partial byte are already zero.
        out.extend(bytes((30 - (-used % 8) + 7)//8))
    return bytes(out)


def parse_model(blob):
    view = memoryview(blob)
    def read_row():
        nonlocal view
        if len(view)<2:
            raise ValueError('missing probability row')
        n = int.from_bytes(view[:2],'little')
        if not n or 2+n>len(view):
            raise ValueError('invalid probability row length')
        d = zlib.decompressobj()
        try:
            raw = d.decompress(view[2:2+n],ROW.size+1)
        except zlib.error as exc:
            raise ValueError('bad probability row') from exc
        if len(raw)!=ROW.size or not d.eof or d.unused_data or d.unconsumed_tail:
            raise ValueError('invalid probability row')
        view = view[2+n:]
        weights = ROW.unpack(raw)
        if min(weights)==0:
            raise ValueError('zero frequency')
        return cdf(weights)
    if len(view)<32:
        raise ValueError('missing row mask')
    mask = int.from_bytes(view[:32],'little')
    view = view[32:]
    shared = read_row()
    rows = [read_row() if mask>>i&1 else shared for i in range(256)]
    if view:
        raise ValueError('trailing model bytes')
    return rows


def decode(packet,size):
    if len(packet)<PREFIX.size:
        raise ValueError('short neural member')
    tag,n,check = PREFIX.unpack_from(packet)
    end = PREFIX.size+n
    if tag!=TAG or n>257*1024+32 or end>len(packet):
        raise ValueError('bad neural member dimensions')
    data = code(parse_model(packet[PREFIX.size:end]),stream=packet[end:],size=size)
    if zlib.crc32(data)!=check:
        raise ValueError('neural checksum mismatch')
    return data
