"""Read-only compatibility with the previous MNAD prediction masks."""
import struct
import zlib

TAG = b'\x04'
TABLE = 65536
PREFIX = struct.Struct('<cI')


def inflate(blob, size):
    d = zlib.decompressobj()
    try:
        raw = d.decompress(blob, size+1)
    except zlib.error as exc:
        raise ValueError('invalid neural deflate stream') from exc
    if len(raw)!=size or not d.eof or d.unused_data or d.unconsumed_tail:
        raise ValueError('invalid neural stream length')
    return raw


def restore(data, table):
    out = bytearray(len(data))
    context = 0
    for i, byte in enumerate(data):
        value = byte ^ table[context]
        out[i] = value
        context = ((context & 255)<<8) | value
    return bytes(out)


def decode(packet, size):
    if len(packet)<=PREFIX.size:
        raise ValueError('truncated neural header')
    tag,n = PREFIX.unpack_from(packet)
    end = PREFIX.size+n
    if tag!=TAG or not n or end>=len(packet):
        raise ValueError('invalid neural header')
    table = inflate(packet[PREFIX.size:end],TABLE)
    return restore(inflate(packet[end:],size),table)
