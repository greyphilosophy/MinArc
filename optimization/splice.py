"""A member packs a prefix over its transmitted alphabet, then copies the suffix."""
import struct
from . import bitpack

HEADER = struct.Struct('<cIB')


def plan(data):
    """Return the cheapest (price, split) among potentially profitable alphabets."""
    seen = set()
    best = None
    for i, symbol in enumerate(data):
        if symbol in seen:
            continue
        # At fixed alphabet, extending the prefix by one costs at most
        # one field byte and saves one suffix byte. Only test the right end.
        if seen:
            option = (price(len(data), i, len(seen)), i)
            if best is None or option < best:
                best = option
        seen.add(symbol)
        if len(seen) > 128:  # Eight-bit ranks cannot beat the raw fallback.
            return best
    if seen:
        option = (price(len(data), len(data), len(seen)), len(data))
        if best is None or option < best:
            best = option
    return best


def price(n, cut, k):
    return HEADER.size + k + (cut * (k-1).bit_length()+7)//8 + n-cut


def choose(data, prior):
    best = plan(data)
    if best is None or best[0] >= len(prior):
        return prior
    cost, cut = best
    alphabet = bytes(sorted(set(data[:cut])))
    ranks = data[:cut].translate(bytes.maketrans(alphabet, bytes(range(len(alphabet)))))
    fields = bitpack._fields(ranks, (len(alphabet)-1).bit_length())
    packet = HEADER.pack(b'A', cut, len(alphabet)) + alphabet + fields + data[cut:]
    if len(packet) != cost or decode(packet, len(data)) != data:
        raise ValueError('alphabet splice replay mismatch')
    return packet


def decode(packet, n):
    if len(packet) < HEADER.size:
        raise ValueError('short alphabet header')
    tag, cut, k = HEADER.unpack_from(packet)
    if (tag != b'A' or not 1 <= k <= min(cut, 128) or cut > n
            or len(packet) != price(n, cut, k)):
        raise ValueError('invalid alphabet dimensions')
    pos = HEADER.size + k
    alphabet = packet[HEADER.size:pos]
    if bytes(sorted(set(alphabet))) != alphabet:
        raise ValueError('invalid alphabet')
    width = (k-1).bit_length()
    stream = memoryview(packet)[pos:]
    out = bytearray()
    for start in range(0, cut, bitpack.LIMIT):
        # Full pages contain a multiple of eight symbols, with no padding.
        ranks, size = bitpack.unpack(width, stream, min(bitpack.LIMIT, cut-start))
        if max(ranks) >= k:
            raise ValueError('rank outside alphabet')
        out.extend(ranks.translate(bytes.maketrans(bytes(range(k)), alphabet)))
        stream = stream[size:]
    out.extend(stream)
    return bytes(out)
