"""Causal shared predictors. Edges always end at a known decoded prefix."""
import struct
import zlib
from .graph_codec import _xor

BLOCK = 8192
SPAN = (1,2,4,8)
HEADER = struct.Struct('<BH')
NAMES = ('deflate','repeat','xor','majority','linear','dictionary','affine','period8')
SEEDS = (0,0,0,0,0,0,2,8)
HISTORY = (0,BLOCK,2*BLOCK,3*BLOCK,2*BLOCK,1,0,0)


def check(ok):
    if not ok:
        raise ValueError('invalid causal generator record')


def predict(kind, history, n, seed):
    check(0<=kind<len(NAMES) and len(history)>=HISTORY[kind] and len(seed)==SEEDS[kind])
    if kind in (0,5):
        return bytes(n)
    if kind==6:
        unit = bytes((seed[0]+i*seed[1])&255 for i in range(256))
    elif kind==7:
        unit = seed
    else:
        unit = history[-BLOCK:]
        if kind>=2:
            a = int.from_bytes(unit,'little')
            b = int.from_bytes(history[-2*BLOCK:-BLOCK],'little')
            if kind==2:
                unit = (a^b).to_bytes(BLOCK,'little')
            elif kind==3:
                c = int.from_bytes(history[-3*BLOCK:-2*BLOCK],'little')
                unit = (a^((a^b)&(a^c))).to_bytes(BLOCK,'little')
            else:
                unit = bytes((2*x-y)&255 for x,y in zip(unit,history[-2*BLOCK:-BLOCK]))
    return (unit*((n+len(unit)-1)//len(unit)))[:n]


def encode_page(history, page):
    check(0<len(page)<=65536)
    count = (len(page)+BLOCK-1)//BLOCK
    best = [b'']+[None]*count
    prices = []
    for i in range(count):
        context = (history[-32768:]+page[:i*BLOCK])[-32768:]
        tail = page[i*BLOCK:]
        for kind in range(len(NAMES)):
            if len(context)<HISTORY[kind] or len(tail)<SEEDS[kind]:
                continue
            seed = tail[:SEEDS[kind]]
            if kind==6:
                seed = bytes((tail[0],(tail[1]-tail[0])&255))
            diff = _xor(tail,predict(kind,context,len(tail),seed))
            kw = {'zdict':context} if kind==5 else {}
            for span in SPAN:
                j = i+span
                if j>count:
                    break
                x = diff[:span*BLOCK]
                payload = b''
                if x.count(0)!=len(x):
                    stream = zlib.compressobj(6,zlib.DEFLATED,-15,**kw)
                    payload = stream.compress(x)+stream.flush()
                if len(payload)>65535:
                    continue
                record = HEADER.pack((span-1)*16+kind,len(payload))+seed+payload
                prices.append((i,j,kind,len(record)))
                if best[j] is None or len(best[i])+len(record)<len(best[j]):
                    best[j] = best[i]+record
    # A path attaining the lower bound certifies the finite edge menu.
    d = list(map(len,best))
    check(all(d[j]<=d[i]+price for i,j,_,price in prices))
    return best[-1], dict(minimum=d[-1],potential=d,prices=prices)


def decode_page(history, body, n, counts=None):
    check(1<=n<=65536)
    out = bytearray()
    pos = 0
    while len(out)<n:
        check(pos+HEADER.size<=len(body))
        control,size = HEADER.unpack_from(body,pos)
        pos += HEADER.size
        kind, span = control&15, (control>>4)+1
        check(kind<len(NAMES) and span in SPAN and (span-1)*BLOCK<n-len(out))
        length = min(span*BLOCK,n-len(out))
        stop = pos+SEEDS[kind]
        check(stop+size<=len(body))
        context = (history[-32768:]+bytes(out))[-32768:]
        pred = predict(kind,context,length,body[pos:stop])
        pos = stop+size
        if size:
            kw = {'zdict':context} if kind==5 else {}
            reader = zlib.decompressobj(-15,**kw)
            try:
                residual = reader.decompress(body[stop:pos],length+1)
            except zlib.error as exc:
                raise ValueError('invalid residual') from exc
            check(len(residual)==length and reader.eof and not reader.unused_data)
            pred = _xor(pred,residual)
        out.extend(pred)
        if counts is not None:
            counts[NAMES[kind]] += 1
    check(pos==len(body))
    return bytes(out)


def encode(data, audit):
    from .graph_codec import PAGE, RAW, SEGMENTS, GENERATED
    from . import segments
    packet = bytearray(b'G')
    for pos in range(0,len(data),65536):
        page = data[pos:pos+65536]
        history = data[max(0,pos-32768):pos]
        body, proof = encode_page(history,page)
        audit['edges'] += len(proof['prices'])
        audit['pages'] += 1
        check(decode_page(history,body,len(page))==page)
        local = segments.encode(page)
        audit['legacy_bytes'] += PAGE.size+min(len(page),len(local))
        if min(len(local),len(page))<=len(body):
            body,mode = (local,SEGMENTS) if len(local)<len(page) else (page,RAW)
        else:
            mode = GENERATED
            check(decode_page(history,body,len(page),audit['uses'])==page)
            audit['promoted'] += 1
        packet.extend(PAGE.pack(mode,len(body)-1))
        packet.extend(body)
    return bytes(packet)
