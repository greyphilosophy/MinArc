"""Decode one trusted research packet from stdin."""
import zlib


def decode(packet):
    if packet[0] == 0:
        return packet[1:]
    pos = 1
    layers = []
    for _ in range(packet[0]-1):
        n = packet[pos]
        pos += 1
        terms = [(packet[i], packet[i+1]) for i in range(pos, pos+2*n, 2)]
        if not n or any(d == 0 for d, _ in terms):
            raise ValueError("invalid rule")
        layers.append(terms)
        pos += 2*n
    out = bytearray(zlib.decompress(packet[pos:]))
    for terms in reversed(layers):
        if len(terms) == 1 and terms[0][1] == 0:
            width = terms[0][0]
            tmp = bytearray(len(out))
            start = 0
            for i in range(width):
                end = start + len(range(i, len(out), width))
                tmp[i::width] = out[start:end]
                start = end
            out = tmp
            continue
        for i in range(len(out)):
            out[i] = (out[i] + sum(c*out[i-d] for d, c in terms if i >= d)) & 255
    return bytes(out)


if __name__ == "__main__":
    import sys
    sys.stdout.buffer.write(decode(sys.stdin.buffer.read()))
