"""Compare public archive sizes with their actual, extracted x86-64 files.

This script only reads bytes. Supply the archives and their extracted files.
An identical stored suffix is a physical observation, not a classification
of every byte in it as arithmetic-coded data.
"""
from pathlib import Path
import hashlib
import json
import sys
import zipfile


def fingerprint(buf):
    return hashlib.sha256(buf).hexdigest()


def measure(directory):
    results=[]
    for n,path in [(574266,'restore'),(570421,'restore'),(567847,'restore'),
                   (548447,'r'),(544546,'r'),(540067,'r')]:
        suffix='.zip' if n==574266 else '.zpaq'
        archive=directory/(str(n)+suffix)
        a=archive.read_bytes()
        b=(directory/str(n)/path).read_bytes()
        if len(a)!=n or not b.startswith(b'\x7fELF\x02\x01') or b[18:20]!=b'>\0':
            raise ValueError('unexpected archive or executable')
        row=dict(archive=n,archive_sha256=fingerprint(a),elf=len(b),elf_sha256=fingerprint(b))
        if suffix=='.zip':
            with zipfile.ZipFile(archive) as z:
                if z.read(z.namelist()[0])!=b:
                    raise ValueError('ZIP mismatch')
        else:
            if not a.endswith(bytes.fromhex('00000000feff')):
                raise ValueError('unexpected trailer')
            i=0
            while i<min(len(b),len(a)-6) and a[-7-i]==b[-1-i]:
                i+=1
            if i<500000:
                raise ValueError('expected a large stored suffix')
            row.update(shared_suffix=i,elf_remainder=len(b)-i,archive_remainder=len(a)-i)
        results.append(row)
    return results


if __name__=='__main__':
    print(json.dumps(measure(Path(sys.argv[1])),indent=2))
