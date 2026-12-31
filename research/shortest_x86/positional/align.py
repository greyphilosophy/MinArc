"""Reprice dictionary and state layouts through the actual packed prefix."""
import ast
import json
from pathlib import Path
import re
import sys
import tempfile

from ..precision.search import image, outer
from .bench import clock, elapsed
from .search import check, masks, sha256, reader, solve
from ..classes.transform_classes import rewrite, handoff
from struct import pack_into, unpack_from


def compact(elf, words, digits):
    key = (256, 1, 185, False)
    code, tokens = reader(*key), solve(words, *key)
    out = bytearray(rewrite(elf, 7, 0))
    check(digits == 104 and unpack_from('<I', out, 234)[0] == 0x400000+991)
    check(len(code) == 22 and len(tokens) == 85)
    for i, shift in ((234, 4), (0x327, -15), (0x386, -15)):
        pack_into('<I', out, i, unpack_from('<I', out, i)[0]+shift)
    for i in (0x10b, 0x126):
        out[i] -= 19
    pack_into('<QQ', out, 96, len(out)-15, len(out)-11)
    out[991:1095] = tokens
    out[246:264] = code
    return bytes(out)


def variants(src, table):
    yield 'control', src, table, 1129
    raw = bytes(map(int, re.findall(r'\d+', table))).ljust(1024, b'\0')
    columns = [raw[i::4] for i in range(4)]
    transposed = ','.join('{' + ','.join(map(str, col)) + '}' for col in columns)
    yield 'columns', src.replace('sta[256][4]', 'sta[4][256]').replace(
        'sta[c][s]', 'sta[s][c]'), transposed, 1024
    line = next(x for x in src.splitlines() if 'words0[]=' in x)
    words = ast.literal_eval(line.split('words0[]=')[1][:-1]).encode() + b'\0'
    check(len(words) == 1129 and words.count(0) == 224)
    for b, width, size in [(27, 5, 3), (27, 3, 2), (32, 3, 2)]:
        # Zero terminates each word. Little-endian groups pad with zeros.
        digits = [x-96 if x else 0 for x in words]
        encoded = bytearray()
        decoded = bytearray()
        for start in range(0, len(words), width):
            n = sum(x*b**j for j, x in enumerate(digits[start:start+width]))
            encoded.extend(n.to_bytes(size, 'little'))
            for _ in range(width):
                n, x = divmod(n, b)
                decoded.append(x+96 if x else 0)
        check(decoded[:len(words)] == words)
        values = ','.join(map(str, encoded))
        decl = f'char *dx[224]; static char words0[{len(decoded)}]; static U8 wd[]={{{values}}};'
        code = f"""char *q=words0;
        for(unsigned i=0;i<sizeof wd;i+={size}){{
            unsigned v=0; __builtin_memcpy(&v,wd+i,{size});
            for(int j=0;j<{width};++j){{
                int x=v%{b}; v/={b}; *q++=x?x+96:0;
            }}
        }}
        q=words0;"""
        yield f'base{b}x{width}', src.replace(line, decl).replace(
            'char *q=words0;', code), table, len(encoded)


def study(control, sources, directory):
    directory.mkdir()
    start = clock()
    ms = masks(control.read_bytes())
    rows = []
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        for line in Path(__file__).with_name('sources.sha256').read_text().splitlines():
            expected, name = line.split()
            data = (sources / name).read_bytes()
            check(sha256(data).hexdigest() == expected)
            (w / name).write_bytes(data)
        packet = (w / 'packet').read_bytes()
        for label, src, table, n in variants((w/'reader').read_text(), (w/'c').read_text()):
            (w/'c').write_text(table)
            inner = image(w, src, packet)
            elf, packed, digits = outer(w, inner, packet[4800:], ms)
            check(len(elf) == 994 + digits + packed + len(packet)-4804)
            if label == 'control':
                check(packed == 13218)
            final = compact(elf, ms, digits)
            digest = sha256(final).hexdigest()
            if label == 'control':
                check(digest == '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f')
            check(handoff(final) == inner)
            (directory / (label+'.run')).write_bytes(final)
            (directory / (label+'.run')).chmod(0o700)
            rows.append(dict(name=label, data=n, packed=packed, outer=len(elf),
                             total=len(final), image=digest, inner=sha256(inner).hexdigest()))
    winner = min(rows, key=lambda row: row['total'])
    return dict(rows=rows, winner=winner['name'], timing=elapsed(start))


if __name__ == '__main__':
    print(json.dumps(study(*map(Path, sys.argv[1:])), indent=2))
