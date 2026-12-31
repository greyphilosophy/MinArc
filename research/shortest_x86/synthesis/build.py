"""Joint pricing for the positional Calgary loader."""
from collections import Counter
from hashlib import sha256
from struct import pack_into, unpack_from

CONTROL = '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f'


def rotate(x, n):
    return ((x << n) | (x >> (8-n))) & 255


def masks(b):
    it = iter(b[995:1080])
    return [(((t//2 or next(it))-71)%256, t%2) for t in it]


def table(rows, n, bias):
    # Preserve the boundary carry over the arithmetic using AH.
    op = bytes([141,64,bias]) if bias else b''
    if n:
        rot = {1:b'\xd0\xc0', 7:b'\xd0\xc8'}.get(n, bytes([192,192,n]))
        op = b'\x9f' + (bytes([4,bias]) if bias else b'') + rot + b'\x9e'
    code = bytes.fromhex('48c12708acd0e87501ac') + op + bytes.fromhex('8807')
    code += bytes([115,254-len(code)]) + bytes.fromhex('83c708')
    code += bytes([226,254-len(code)])
    digits = bytearray()
    for x,end in rows:
        z = (rotate(x,(8-n)%8)-bias)%256
        digits.extend([2*z+end] if 0<z<128 else [end,z])
    return code, bytes(digits)


def emit(b, code, digits, anchor, reuse):
    # All offsets refer to the original image. The anchor is relative
    # to the first of twelve float constants. The last four stay contiguous.
    if anchor not in range(0,40,4) or 0 not in b[947+anchor:995]:
        raise ValueError("anchor must terminate inside the constant pool")
    changes = {246:(268,code),995:(1080,digits)}
    if reuse:
        changes[0x22a] = (0x22f,b'\x03\x06' if anchor==16 else bytes([3,70,(16-anchor)%256]))
    for off,target in [(0x110,16),(0x115,0),(0x198,4),(0x21c,8),(0x221,12),
                       (0x23e,20),(0x27d,24),(0x2cb,44)]:
        end = off+(3 if off==0x115 else 5)
        op = bytearray(b[off:end])
        op[-1] = (target-anchor)%256
        if anchor==target:
            op[-2] -= 64
            op.pop()
        changes[off] = (end,op)
    def loc(x):
        return x+sum(len(data)-(end-start) for start,(end,data) in changes.items() if end<=x)
    out = bytearray(b)
    for start,(end,data) in sorted(changes.items(), reverse=True):
        out[start:end] = data
    offset = 48+len(digits)-anchor
    if not (0 < offset <= 123 and -128 <= -84-anchor <= 127):
        raise ValueError('cursor')
    out[loc(0x10f)] = offset
    out[loc(0x12a)] = offset+4
    out[loc(0x28e)] = (-84-anchor)%256
    out[loc(0x2e4)] = (loc(0x2b5)-loc(0x2e5))%256
    for end,target in [(0x312,0x163),(0x328,0x147)]:
        pack_into('<i',out,loc(end)-4,loc(target)-loc(end))
    for off in (234,0x32b,0x38a):
        old = unpack_from('<I',b,off)[0]-0x400000
        pack_into('<I',out,loc(off),0x400000+loc(old))
    for off in (96,104):
        pack_into('<Q',out,off,unpack_from('<Q',b,off)[0]+len(out)-len(b))
    return bytes(out)


def solve(b):
    if sha256(b).hexdigest()!=CONTROL:
        raise ValueError('positional input')
    rows = masks(b)
    best = None
    counts = Counter()
    for n in range(8):
        for bias in range(256):
            code,digits = table(rows,n,bias)
            for a in range(0,40,4):
                if 48+len(digits)-a>123:
                    continue
                for reuse in (False,True):
                    saving = int(a in (0,4,8,12,16,20,24,44))+reuse*(2+int(a==16))
                    price = len(b)-107+len(code)+len(digits)-saving
                    counts[price] += 1
                    if best is None or price < best[0]:
                        best = price,n,bias,a,reuse
    price,n,bias,a,reuse = best
    code,digits = table(rows,n,bias)
    out = emit(b,code,digits,a,reuse)
    if len(out)!=price or out[-(len(b)-1080):]!=b[1080:]:
        raise ValueError('pricing mismatch')
    return out,dict(size=price,rotation=n,bias=bias,anchor=a,reuse=reuse,
                    code=len(code),digits=len(digits),layouts=sum(counts.values()),
                    ties=counts[price],sha=sha256(out).hexdigest())


def overlap(image, count, word):
    """Let the line stream borrow the first count bytes of the picture.
    The second call returns with ESI just past the borrowed bytes, EDX zero.
    Rewind ESI and write the entire picture including the implicit zeros.
    """
    if count == 0:
        return image
    if not 1 <= count <= 4:
        raise ValueError('overlap width')
    buf = bytearray(image)
    end = len(buf)-18271
    tail = word.to_bytes(4,'big')
    if buf[end:end+count] != tail[-count:]:
        raise ValueError('prefix')
    buf[end-4:end] = tail[:-count]
    # Addresses below are expressed relative to the constant pool.
    base = unpack_from('<I',image,234)[0]-0x400000-48
    call = base-0x35
    pack_into('<I',buf,call-4,0x87fdc-18275)
    buf[base-0x84+1] += 12  # short failure branch
    for addr in (call-13,call):
        buf[addr+1] += 12
    # Rewind and write 18275 bytes. The helper is 27 bytes past
    # the new call's return address, just as it was before insertion.
    buf[call+5:call+5] = bytes([131,238,count])+bytes.fromhex('66ba6347e81b000000')
    for off in (234,base-0x88,base-0x29+12):
        pack_into('<I',buf,off,unpack_from('<I',buf,off)[0]+12)
    for off in (96,104):
        pack_into('<Q',buf,off,unpack_from('<Q',buf,off)[0]+12-count)
    return bytes(buf)


def endpoints(lo, hi, prefix):
    for n in range(1,5):
        modulus = 256**n
        residue = int.from_bytes(prefix[:n], 'big')
        value = lo+(residue-lo)%modulus
        if value<=hi:
            yield n,value
