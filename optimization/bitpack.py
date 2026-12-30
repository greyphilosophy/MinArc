"""Byte prices and wire format for low-bit fields with high-byte exceptions.

Each independent page has an external decoded length. The control byte is
shared with the transform descriptor. All bit streams are LSB first, and
indices and counts are little-endian. Exception payloads use page order.
"""
import struct

LIMIT = 4096
NONE, BITMAP, SPARSE = range(3)
_COUNT = struct.Struct("<H")
_PAIR = struct.Struct("<HB")
_LOW = tuple(bytes(range(1 << k)) for k in range(8))


def _exception_cost(count, bitmap):
    if not count:
        return 0, NONE
    if bitmap + count <= 2 + 3 * count:
        return bitmap + count, BITMAP
    return 2 + 3 * count, SPARSE


def quote(sample: bytes, n: int) -> tuple[int, int, int]:
    """Minimum (body bytes, low width, exception mode) for a partial page.

    sample contains values from distinct positions in the transformed page.
    With n fixed, completing the page can only increase each width's count
    of high bytes. Every width's price is monotone in that count, so the
    minimum is a lower bound, exact when all n values are known.
    """
    if not 1 <= n <= LIMIT or len(sample) > n:
        raise ValueError("invalid bitpack sample length")
    if not isinstance(sample, bytes):
        sample = bytes(sample)
    bitmap = (n + 7) // 8
    # Even one bit per value costs 'bitmap'. Small samples can certify k=0
    # as the cheapest *bound*, without scanning any other widths.
    if len(sample) * 3 + 2 <= bitmap:
        cost, mode = _exception_cost(len(sample) - sample.count(0), bitmap)
        return cost, 0, mode

    best = (n, 8, NONE)
    # Higher widths have fewer exceptions but larger low-bit streams.
    # Pair the cheapest stream with the smallest count to bound each group.
    for lo, hi in ((0, 3), (4, 7)):
        if (n*lo + 7)//8 >= best[0] and best[1] < lo:
            break
        count = len(sample.translate(None, _LOW[hi]))
        floor, mode = _exception_cost(count, bitmap)
        if (n*lo + 7)//8 + floor > best[0]:
            continue
        for k in range(lo, hi+1):
            fields = (n*k + 7)//8
            if fields + floor > best[0]:
                break
            if k == hi:
                cost, kind = floor, mode
            else:
                high = len(sample.translate(None, _LOW[k]))
                cost, kind = _exception_cost(high, bitmap)
            best = min(best, (fields + cost, k, kind))
    return best


def _fields(data, k):
    if k == 8:
        return bytearray(data)
    out = bytearray()
    if k:
        mask = (1 << k) - 1
        value = used = 0
        for x in data:
            value |= (x & mask) << used
            used += k
            if used >= 8:
                out.append(value & 255)
                value >>= 8
                used -= 8
        if used:
            out.append(value)
    return out


def pack(data: bytes) -> tuple[int, bytes]:
    """Return control with depth bits clear and the cheapest exact body."""
    price, k, mode = quote(data, len(data))
    body = _fields(data, k)
    if mode == BITMAP:
        start = len(body)
        body.extend(bytes((len(data)+7)//8))
        for i, x in enumerate(data):
            if x >> k:
                body[start + i//8] |= 1 << (i%8)
                body.append(x >> k)
    elif mode == SPARSE:
        count = (price - len(body) - _COUNT.size) // _PAIR.size
        body.extend(_COUNT.pack(count))
        for i, x in enumerate(data):
            if x >> k:
                body.extend(_PAIR.pack(i, x >> k))
    if len(body) != price:
        raise ValueError("inconsistent bitpack price")
    return k | (mode << 6), bytes(body)


def _bits(stream, width):
    size = (width + 7)//8
    if len(stream) < size:
        raise ValueError("short bit stream")
    if width % 8 and stream[size-1] >> (width % 8):
        raise ValueError("nonzero bit padding")
    return size


def unpack(control: int, stream: bytes | memoryview, n: int) -> tuple[bytes, int]:
    """Decode one body prefix. Bits 4 and 5 are handled by the caller."""
    k, mode = control & 15, control >> 6
    if (not 1 <= n <= LIMIT or not 0 <= control <= 255 or k > 8
            or mode > SPARSE or (k == 8 and mode != NONE)):
        raise ValueError("invalid bitpack control or length")
    pos = _bits(stream, k*n)
    if k == 8:
        return bytes(stream[:n]), n
    out = bytearray(n)
    if k:
        mask = (1 << k) - 1
        value = used = j = 0
        for i in range(n):
            if used < k:
                value |= stream[j] << used
                used += 8
                j += 1
            out[i] = value & mask
            value >>= k
            used -= k

    def restore(i, high):
        if not 0 < high < (1 << (8-k)):
            raise ValueError("invalid high byte")
        out[i] |= high << k

    if mode == BITMAP:
        start = pos
        pos += _bits(memoryview(stream)[start:], n)
        body = pos
        for i in range(n):
            if stream[start + i//8] & (1 << (i%8)):
                if pos >= len(stream):
                    raise ValueError("short bitmap exceptions")
                restore(i, stream[pos])
                pos += 1
        if pos == body:
            raise ValueError("empty exception bitmap")
    elif mode == SPARSE:
        if len(stream) < pos + _COUNT.size:
            raise ValueError("short exception count")
        count, = _COUNT.unpack_from(stream, pos)
        pos += _COUNT.size
        if not 1 <= count <= n or pos + count*_PAIR.size > len(stream):
            raise ValueError("invalid sparse exception count")
        last = -1
        for _ in range(count):
            i, high = _PAIR.unpack_from(stream, pos)
            if not last < i < n:
                raise ValueError("invalid sparse index")
            restore(i, high)
            last = i
            pos += _PAIR.size
    return bytes(out), pos
