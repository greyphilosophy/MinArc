"""Matched, finite insufficiency tests for General. No external code execution."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import nullcontext
import json
import struct
import subprocess

from . import sets
from research.calgary_witness import ORDER, CHAMP as PIN
from calgary_outcomes import table, sha, CORPUS
import minarc

ROWS = struct.Struct('<BH')


def require(ok):
    if not ok:
        raise ValueError('insufficiency evidence mismatch')


def files(folder):
    manifest = minarc.ROOT/'research/calgary.sha256'
    entries = []
    for line in manifest.read_text().splitlines():
        digest,name = line.split()
        data = (folder/name).read_bytes()
        require(sha(data).hex()==digest)
        entries.append((name,data))
    require(len(entries)==14 and sorted(ORDER)==sorted(k for k,_ in entries))
    return sorted(entries)


def compare(controls, candidate):
    """Only call after verifying the same target for every control."""
    require(controls and all(type(n) is int and n>=0 for n in [*controls,candidate]))
    gain = min(controls)-candidate
    return dict(controls=controls,candidate=candidate,saving=gain,
                verdict='strict improvement' if gain>0 else 'no separation')


def reverse_rows(x,width):
    require(0<width<=65535 and len(x)%width==0)
    return b''.join(x[i:i+width] for i in reversed(range(0,len(x),width)))


def bit_fields(k):
    if k==sets.HIST:
        return 3
    if 36<=k<sets.HIST:
        return 1
    require(k in range(1,32) and k!=16)
    return 0


def tight(x,path):
    """Reprice exactly the same segmentation, counts and ranks at bit precision."""
    bits = value = 0

    def put(v,w):
        nonlocal bits,value
        require(0<=v<1<<w)
        value |= v<<bits
        bits += w

    start = 0
    for j,d in path:
        end = min(j*4,len(x))
        y = x[start:end]
        put(len(y)-1,6)
        put(d[0],7)
        n = len(y)*4
        require(len(d)==1+bit_fields(d[0]))
        for count in d[1:]:
            put(count,n.bit_length())
        digits = b''.join(sets.DIGITS[b] for b in y)
        put(sets.walk(n,d,digits),(sets.size(n,d)-1).bit_length())
        start = end
    require(start==len(x))
    return b'J\1'+value.to_bytes((bits+7)//8,'little'), bits


def expand(packet,length):
    """Return the original S records. The stream length is known from the frame."""
    require(packet[:2]==b'J\1' and length>0)
    pos = 0
    value = int.from_bytes(packet[2:],'little')

    def take(w):
        nonlocal pos
        pos += w
        require(pos<=8*(len(packet)-2))
        return (value>>(pos-w)) & ((1<<w)-1)

    result = bytearray(b'S\1')
    while length:
        size,k = take(6)+1,take(7)
        require(size<=length)
        n = 4*size
        h = [take(n.bit_length()) for _ in range(bit_fields(k))]
        require(all(v<256 for v in h))
        desc = bytes([k,*h])
        cardinality = sets.size(n,desc)
        r = take((cardinality-1).bit_length())
        require(r<cardinality)
        result.append(size)
        result.extend(desc)
        result.extend(r.to_bytes(sets.width(cardinality),'little'))
        length -= size
    require((pos+7)//8==len(packet)-2 and value>>pos==0)
    return bytes(result)


def guidance(native,n):
    require(native[:4]==b'OCSW' and native[12:14]==b'\x08\x07' and native[24]==4)
    x = native[25:25+(n+32767)//32768]
    d,path = sets.plan(x,4,Counter())
    aligned = sets.encode(x,True,(d,path))
    compact,bits = tight(x,path)
    require(expand(compact,len(x))==aligned)
    rest = native[:25]+native[25+len(x):]
    require(sets.decode(aligned+rest,n)==native)
    # Depth one allows either a leaf or exactly one binary split.
    shallow = [2+sets.floor_price(sets.counts(x))] if len(x)<=64 else []
    for i in range(4,len(x),4):
        if max(i,len(x)-i)<=64:
            shallow.append(2+sets.floor_price(sets.counts(x[:i]))+sets.floor_price(sets.counts(x[i:])))
    return dict(original=len(x),fixed_bytes=len(rest),cuts=[min(j*4,len(x)) for j,_ in path],
                recursion=compare(shallow,len(aligned)) if shallow else None,
                description=compare([len(aligned)],len(compact)),body_bits=bits,
                expanded_sha256=sha(aligned).hex(),compact_hex=compact.hex())


def layouts(entries):
    corpus = dict(entries)
    for key in ('A','R','O','OR'):
        names = ORDER if 'O' in key else sorted(corpus)
        layout = [(name,corpus[name]) for name in names]
        params = ROWS.pack(names.index('pic'),216) if 'R' in key else b''
        yield key,layout,params


def transform(entries,params):
    if not params:
        return entries
    index,width = ROWS.unpack(params)
    require(index<len(entries))
    return [(k,reverse_rows(y,width) if i==index else y)
            for i,(k,y) in enumerate(entries)]


def run_native(w,data):
    w.mkdir()
    (w/'input').write_bytes(data)
    exe = minarc.CORE/'outcomes'
    subprocess.run([exe,'encode','input','ocm','ada','local'],cwd=w,check=True)
    with (w/'out').open('wb') as f:
        subprocess.run([exe,'decode','local'],cwd=w,stdout=f,check=True)


def packet(w,data):
    require((w/'input').read_bytes()==data and (w/'out').read_bytes()==data)
    b = (w/'local').read_bytes()
    require(b[:4]==b'OCSW' and int.from_bytes(b[4:8],'little')==len(data))
    return b


def envelope(entries,params,packets):
    # Research envelope. One member, or a separately framed member per
    # file. Directory order is the actual traversal order. The outer
    # checksum always refers to untransformed bytes.
    data = b''.join(y for _,y in entries)
    head = minarc.HEADER.pack(b'INS1',len(data),len(packets),sha(data))
    mode = bytes([int(bool(params))+2*int(len(packets)>1)])
    frames = b''.join(minarc.FRAME.pack(int.from_bytes(p[4:8],'little'),len(p),sha(p))+p
                      for p in packets)
    return table(entries)+head+mode+params+frames


def charge(entries,params,packets):
    archive = envelope(entries,params,packets)
    return dict(total=len(archive),native=sum(map(len,packets)),frames=len(packets),
                overhead=len(archive)-sum(map(len,packets)),sha256=sha(archive).hex())


def audit(root,entries,champion):
    require(champion.stat().st_size==511909 and minarc.digest(champion)==PIN)
    require(len(entries)==14 and sha(b''.join(y for _,y in sorted(entries))).hex()==CORPUS)
    scores = {}
    for key,layout,params in layouts(entries):
        source = transform(layout,params)
        data = b''.join(x for _,x in source)
        pkt = packet(root/key,data)
        require(sorted(transform(source,params))==sorted(entries))
        scores[key] = charge(layout,params,[pkt])
        if key=='A':
            guide = guidance(pkt,len(data))
    singles = [packet(root/'cold'/k,x) for k,x in entries]
    scores['cold'] = charge(entries,b'',singles)
    a,r,o,b,cold = [scores[k]['total'] for k in ('A','R','O','OR','cold')]
    return dict(scope='Calgary 14 / installed OCSW / finite INS1 controls',
                target_sha256=CORPUS,verified_files=len(entries),prices=scores,
                primitive=compare([a],r),order=compare([a],o),composition=compare([a,r,o],b),
                sharing=compare([cold],a),
                native_sharing=compare([scores['cold']['native']],scores['A']['native']),
                guidance=guide,
                champion=dict(bytes=511909,sha256=PIN,verification='archive identity only',
                              fixed_bytes_above_champion=guide['fixed_bytes']-511909,
                              portable_reference_prices=[634064,631032,630769],
                              conditional_portable_gap=630769-511909))


def main(folder,champion,keep=None):
    entries = files(folder)
    require(champion.stat().st_size==511909 and minarc.digest(champion)==PIN)
    if keep is not None:
        keep.mkdir()
    with (TemporaryDirectory() if keep is None else nullcontext(keep)) as tmp:
        root = Path(tmp).resolve()
        for key,layout,params in layouts(entries):
            run_native(root/key,b''.join(y for _,y in transform(layout,params)))
        (root/'cold').mkdir()
        for k,x in entries:
            run_native(root/'cold'/k,x)
        print(json.dumps(audit(root,entries,champion),indent=2))
