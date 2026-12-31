"""OFT1. Minimize a bounded recursive parse, charging every tag and split."""
import bz2
import re
import struct
import zlib

from . import paq_filters

DEPTH = 4
LIMIT = 64 << 20
SPLIT = struct.Struct("<II")


def boundary(data):
    """Choose a byte-class discontinuity in the middle half of the span."""
    step = 4096
    def signature(block):
        text = len(re.findall(rb'[ -~\t\r\n]',block))
        return text, block.count(0) + block.count(255)
    values = [signature(data[i:i+step]) for i in range(0,len(data)-step+1,step)]
    def score(i):
        return sum(abs(x-y) for x,y in zip(values[i-1],values[i]))
    index = max(range(len(values)//4,3*len(values)//4+1),key=score)
    return index*step if score(index)>=step//4 else len(data)//2


def node(data, depth, wave=None):
    best = min(b'L'+data,b'Z'+zlib.compress(data,9),b'B'+bz2.compress(data),key=len)
    prefix = {}
    filtered = None
    if depth:
        for mode,raw in paq_filters.transforms(data, wave=wave):
            # Forward differences depend only on earlier bytes. Share the
            # left prefix, never a right child or an unarmored stream.
            if 5 <= mode <= 7 and depth > 1 and len(data) >= 32768:
                prefix[mode] = memoryview(raw)
            # Recurse only on strictly smaller canonical text decodings.
            if 1<=mode<=3 and 0<len(raw)<len(data):
                wire = b"ACD"[mode-1:mode]+struct.pack('<I',len(raw))+node(raw,depth-1)
            else:
                wire = b'F'+bytes([mode])+zlib.compress(raw,9)
            filtered = wire if filtered is None else min(filtered,wire,key=len)
    if depth and len(data)>=32768:
        k = boundary(data)
        left = node(data[:k],depth-1,prefix or None)
        right = node(data[k:],depth-1)
        split = b'S'+SPLIT.pack(k,len(left))+left+right
        best = min(best,split,key=len)
    # Preserve leaf, split, filter tie order.
    if filtered is not None:
        best = min(best,filtered,key=len)
    return best


def encode(data):
    if not 0<len(data)<=LIMIT:
        raise ValueError('invalid tree size')
    return b'OFT1'+node(data,DEPTH)


def read(packet,n,depth):
    if not packet or not 0<n<=LIMIT:
        raise ValueError('invalid node')
    tag,body = packet[:1],packet[1:]
    if tag==b'L':
        raw = body
    elif tag in (b'Z',b'B'):
        stream = zlib.decompressobj() if tag==b'Z' else bz2.BZ2Decompressor()
        try:
            raw = stream.decompress(body,n+1)
        except (OSError,zlib.error) as exc:
            raise ValueError('bad compressed leaf') from exc
        if not stream.eof or stream.unused_data:
            raise ValueError('invalid compressed extent')
    elif depth and tag==b'S' and len(body)>=8:
        k,size = SPLIT.unpack_from(body)
        if not (0<k<n and 0<size<len(body)-8):
            raise ValueError('invalid split')
        raw = read(body[8:8+size],k,depth-1)+read(body[8+size:],n-k,depth-1)
    elif depth and tag in (b'A',b'C',b'D') and len(body)>4:
        k = int.from_bytes(body[:4],'little')
        if not 0<k<n<=1<<20:
            raise ValueError('invalid armor extent')
        raw = paq_filters.ARMOR[b'ACD'.index(tag)][1](read(body[4:],k,depth-1))
    elif depth and tag==b'F':
        raw = paq_filters.restore(b'OCF1'+body,n)
    else:
        raise ValueError('unknown or too deep format tree')
    if len(raw)!=n:
        raise ValueError('incorrect node length')
    return raw


def restore(packet,n):
    if packet[:4]!=b'OFT1':
        raise ValueError('bad format tree')
    return read(packet[4:],n,DEPTH)
