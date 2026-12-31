"""OCF1 whole-member filters. Only exact forward/inverse pairs are offered."""
import base64
import binascii
import re
import zlib

ARMOR = ((base64.b64decode, base64.b64encode),
         (base64.b85decode, base64.b85encode),
         (base64.a85decode, base64.a85encode))


def branches(data, direction):
    result = bytearray(data)
    pos = 0
    while pos + 5 <= len(data):
        if data[pos] in (232, 233):
            value = int.from_bytes(data[pos+1:pos+5], 'little')
            target = (value + direction*(pos+5)) & 0xffffffff
            result[pos+1:pos+5] = target.to_bytes(4, 'little')
            pos += 5
        else:
            pos += 1
    return bytes(result)


def delta(data, stride, inverse):
    result = bytearray(data)
    source = result if inverse else data
    sign = 1 if inverse else -1
    for i in range(stride, len(data)):
        result[i] = (data[i] + sign*source[i-stride]) & 255
    return bytes(result)


def transforms(data, *, wave=None):
    if b'\r\n' in data and data.count(b'\n') == data.count(b'\r\n'):
        yield 0, data.replace(b'\r\n', b'\n')
    # Python's base85 routines allocate one object per group. Bound scratch use.
    if len(data) <= 2**20 and re.fullmatch(rb'[!-~]+', data):
        for mode, (decode, encode) in enumerate(ARMOR, 1):
            try:
                raw = decode(data)
            except (ValueError, binascii.Error):
                continue
            if len(raw) <= len(data) and encode(raw) == data:
                yield mode, raw
    if data.startswith((b'MZ', b'\x7fELF')):
        yield 4, branches(data, 1)
    if data.startswith(b'RIFF') and data[8:12] == b'WAVE':
        for mode, stride in enumerate((1, 2, 4), 5):
            yield mode, (delta(data, stride, False) if wave is None else wave[mode][:len(data)])


def offers(data):
    for mode, raw in transforms(data):
        yield b'OCF1' + bytes([mode]) + zlib.compress(raw, 9)


def restore(packet, n):
    if len(packet) < 6 or packet[:4] != b'OCF1' or not 0 < n <= 64*2**20:
        raise ValueError('invalid OCF1 header')
    mode = packet[4]
    if mode > 7 or (1 <= mode <= 3 and n > 2**20):
        raise ValueError('invalid OCF1 mode or size')
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(packet[5:], n+1)
    except zlib.error as exc:
        raise ValueError('invalid OCF1 stream') from exc
    if len(raw) > n or not stream.eof or stream.unused_data:
        raise ValueError('invalid OCF1 extent')
    if mode == 0:
        if len(raw)+raw.count(b'\n') != n:
            raise ValueError('invalid line count')
        data = raw.replace(b'\n', b'\r\n')
    elif mode <= 3:
        data = ARMOR[mode-1][1](raw)
    elif mode == 4:
        data = branches(raw, -1)
    else:
        data = delta(raw, 1 << (mode-5), True)
    if len(data) != n:
        raise ValueError('invalid OCF1 length')
    return data
