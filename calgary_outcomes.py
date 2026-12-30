"""Reproduce and unpack the 14-file OCM4, Adaptive5, switching and bank comparison."""
import argparse
import hashlib
import json
import os
from switch_audit import inspect_packet
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

import minarc

CORPUS = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
REFERENCE = {
    b'OCM4': '577efeecfcf39ccae0dcf68e5c64a3bcc7b64ca266c9427cb47a8247b80c4836',
    b'OC5A': '267fdda545a7c6ac289cff054908058a24e16ba4bc0caa8633ec7c7eb83c1880',
}


def sha(data):
    return hashlib.sha256(data).digest()


def table(entries):
    header = bytearray(struct.pack('<4sH', b'MFD1', len(entries)))
    for name, data in entries:
        b = name.encode()
        header += bytes([len(b)]) + b + struct.pack('<I', len(data))
    return bytes(header) + struct.pack('<I', zlib.crc32(header))


def unpack(blob):
    magic, count = struct.unpack_from('<4sH', blob)
    if magic != b'MFD1' or count != 14:
        raise ValueError('expected a Calgary directory')
    pos, files = 6, {}
    for _ in range(count):
        n = blob[pos]
        name = blob[pos+1:pos+1+n].decode()
        if not name.isascii() or not name.isalnum() or name in files:
            raise ValueError('invalid Calgary filename')
        pos += n+1
        files[name], = struct.unpack_from('<I', blob, pos)
        pos += 4
    if zlib.crc32(blob[:pos]) != struct.unpack_from('<I', blob, pos)[0]:
        raise ValueError('bad directory checksum')
    with tempfile.TemporaryDirectory() as td:
        archive, raw = Path(td)/'archive', Path(td)/'raw'
        archive.write_bytes(blob[pos+4:])
        subprocess.run([sys.executable, minarc.__file__, 'decompress', archive, raw],
                       check=True, stdout=subprocess.DEVNULL)
        if raw.stat().st_size != sum(files.values()) or minarc.digest(raw) != CORPUS:
            raise ValueError('wrong Calgary content')
        with raw.open('rb') as f:
            return [(name, f.read(n)) for name,n in files.items()]


def benchmark(folder, dest):
    entries = sorted((p.name.lower(),p.read_bytes()) for p in folder.iterdir() if p.is_file())
    data = b''.join(b for _,b in entries)
    header = table(entries)
    if len(entries) != 14 or len(header) != 143 or sha(data).hex() != CORPUS:
        raise ValueError('expected only the 14 Calgary files')
    dest.mkdir()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        raw, archive = root/'input', root/'bank'
        raw.write_bytes(data)
        paths = [root/name for name in ('ocm','adaptive','switch')]
        proc = subprocess.run([minarc.CORE/'outcomes','encode',raw,*paths],
                              env=dict(os.environ,MINARC_SWITCH_COSTS='1'),
                              capture_output=True,text=True,check=True)
        packets = [p.read_bytes() for p in paths]
        audit = inspect_packet(packets[-1],proc.stderr)
        (dest/'costs.log').write_text(proc.stderr)
        (dest/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
        candidates = {}
        for name, pkt in zip(('OCM4','Adaptive5','Switch'),packets,strict=True):
            magic = b'MNA5' if name=='Switch' else b'MNA4'
            member = minarc.HEADER.pack(magic,len(data),8<<20,sha(data))
            member += minarc.FRAME.pack(len(data),len(pkt),sha(pkt)) + pkt
            # Original standalone readers used MNA1. Only normalize magic for comparison.
            if name!='Switch' and sha(header+b'MNA1'+member[4:]).hex() != REFERENCE[pkt[:4]]:
                raise ValueError('reference mismatch for '+name)
            candidates[name] = header+member
        report = json.loads(subprocess.check_output(
            [sys.executable,minarc.__file__,'compress',raw,archive,'--bank']))
        candidates['Bank'] = header+archive.read_bytes()
        if len(candidates['Bank']) != min(len(header)+report['bank']['unswitched_bytes'],
                                          len(candidates['Switch'])):
            raise ValueError('bank size regression')
        for name, blob in candidates.items():
            if unpack(blob) != entries:
                raise ValueError('reconstruction mismatch for '+name)
            (dest/(name+'.mfd')).write_bytes(blob)
            print(name,len(blob),sha(blob).hex(),flush=True)
        (dest/'bank.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['benchmark','unpack'])
    parser.add_argument('source',type=Path)
    parser.add_argument('dest',type=Path)
    args = parser.parse_args()
    if args.mode == 'benchmark':
        benchmark(args.source,args.dest)
    else:
        entries = unpack(args.source.read_bytes())
        args.dest.mkdir()
        for name,content in entries:
            with (args.dest/name).open('xb') as stream:
                stream.write(content)
