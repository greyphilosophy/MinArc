"""Run python -m research.shortest_x86.capacity.phrase_curve /path/to/calgary."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from optimization import sfx

HERE = Path(__file__).resolve().parent
FLAGS = ['g++', '-std=c++17', '-ffp-contract=off', '-march=x86-64',
         '-fno-math-errno', '-DMODE=1', '-DPARALLEL=8', '-DEXPERT_WIDTH=32',
         '-DRATE64=2']


def edit(src, old, new):
    if src.count(old) != 1:
        raise ValueError('dual.cpp changed: ' + old)
    return src.replace(old, new)


def build(work, raw, data, entries, *, source=None):
    src = source if source is not None else (HERE/'dual.cpp').read_text()
    flags = FLAGS + [f'-DLENGTH={len(data)}']
    table = b''.join(entries)
    if entries:
        assert len(entries) == 16 and all(len(w) == 3 for w in entries)
        src = edit(src, 'auto src=packet;', 'auto src=packet+48;')
        src = edit(src, 'for(U off=0;off<LENGTH;){', f"""
        static unsigned char expanded[{len(raw)}];
        U size=0;
        for(U i=0;i<LENGTH;i++){{
            U b=result[i];
            if(b>=240){{
                for(U k=0;k<3;k++)expanded[size++]=packet[3*(b-240)+k];
            }}else expanded[size++]=b==239?result[++i]:b;
        }}
        if(size!={len(raw)})call(60,3);
        for(U off=0;off<size;){{""")
        src = edit(src, 'result+off,LENGTH-off', 'expanded+off,size-off')
    else:
        src = '#ifdef ENCODE\n#include <cmath>\n#endif\n' + edit(src, 'int byte=getchar();',
                                          'double bits=0; int byte=getchar();')
        src = edit(src, 'U y=(byte>>bit)&1;', '''U y=(byte>>bit)&1;
            bits-=std::log2((y?prob:65536-prob)/65536.);
            if(!bit)fwrite(&bits,sizeof bits,1,stderr);''')
    (work/'model.cpp').write_text(src)

    def run(*args, **kw):
        return subprocess.run(args, cwd=work, check=True, timeout=900, **kw)

    run(*flags, '-O3', '-DENCODE', 'model.cpp', '-o', 'encode')
    encoded = run('./encode', input=data, capture_output=True)
    (work/'payload').write_bytes(table + encoded.stdout)
    run(*flags, '-Oz', '-nostdlib', '-static', '-no-pie', '-fno-pie',
        '-ffreestanding', '-fno-stack-protector', '-fno-exceptions',
        '-fno-asynchronous-unwind-tables', '-Wl,--build-id=none,-T,'+str(sfx.BASE/'image.ld'),
        'model.cpp', sfx.BASE/'packet.S', '-o', 'image')
    image = work/'image'
    sfx.strip_sections(image)
    with tempfile.TemporaryDirectory() as empty:
        out = subprocess.check_output([image], cwd=empty, env={}, timeout=900,
                                      stdin=subprocess.DEVNULL)
    if out != raw:
        raise ValueError('standalone mismatch')
    n = image.stat().st_size
    stream = len(encoded.stdout)
    row = dict(total=n, stream=stream, dictionary=len(table), reader=n-stream-len(table),
               tokens=len(data), sha256=hashlib.sha256(image.read_bytes()).hexdigest())
    return row, np.frombuffer(encoded.stderr, dtype=np.float64)


def synthesize(raw, bits, prices):
    # Integer units of 1/256 bit. Escape cost is a proxy, like token prices.
    if len(bits) != len(raw) or not np.isfinite(bits).all() or len(raw) < 3:
        raise ValueError('invalid trace')
    literals = np.rint(bits*256).astype(np.int64)
    literals += 2048*(np.frombuffer(raw, dtype=np.uint8) >= 239)
    windows = np.lib.stride_tricks.sliding_window_view(literals, 3).sum(axis=1)
    codes = np.frombuffer(raw, dtype=np.uint8).astype(np.int64)
    keys = (codes[:-2]<<16) + (codes[1:-1]<<8) + codes[2:]
    words, indices = np.unique(keys, return_inverse=True)
    if len(words) < 20:
        raise ValueError('need 20 distinct triples')
    scores = np.bincount(indices.reshape(-1), weights=np.maximum(windows-256*prices[-1], 0))
    pool = [int(words[i]).to_bytes(3, 'big') for i in np.argsort(-scores, kind='stable')[:20]]
    entries = pool[:16]
    costs = literals.tolist()
    n = len(raw)
    for step in range(2):
        lookup = {w: i for i, w in enumerate(entries)}
        dp = [0]*(n+1)
        take = bytearray(n)
        for j in reversed(range(n)):
            dp[j] = costs[j]+dp[j+1]
            i = lookup.get(raw[j:j+3])
            if i is not None and 256*prices[i]+dp[j+3] < dp[j]:
                dp[j] = 256*prices[i]+dp[j+3]
                take[j] = 240+i
        out = bytearray()
        gains = [0]*16
        j = 0
        while j < n:
            if take[j]:
                i = take[j]-240
                gains[i] += sum(costs[j:j+3])-256*prices[i]
                out.append(take[j])
                j += 3
            else:
                if raw[j] >= 239:
                    out.append(239)
                out.append(raw[j])
                j += 1
        yield bytes(out), entries, dp[0]
        keep = sorted(range(16), key=lambda i: -gains[i])[:12]
        entries = [entries[i] for i in keep]+pool[16:]


def bench(path):
    raw = path.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        base, bits = build(work, raw, raw, [])
        rows = [dict(base, plan='identity')]
        for label, prices in [('flat', [7]*16), ('tier', [5]*4+[8]*12)]:
            for step, (data, entries, proxy) in enumerate(synthesize(raw, bits, prices)):
                row, _ = build(work, raw, data, entries)
                rows.append(dict(row, plan=label+str(step), proxy=proxy,
                                 phrases=b''.join(entries).hex()))
        return dict(input=hashlib.sha256(raw).hexdigest(), rows=rows)


def certify(results):
    proof = (HERE/'PhraseCurve.lean').read_text()
    for name in ('book1', 'obj2', 'pic'):
        rows = results[name]['rows']
        if [r['plan'] for r in rows] != ['identity', 'flat0', 'flat1', 'tier0', 'tier1']:
            raise ValueError('incomplete menu')
        fields = ('reader', 'dictionary', 'stream', 'total')
        if any(type(r[k]) is not int or r[k] < 0 for r in rows for k in fields):
            raise ValueError('invalid measurement')
        winner = min(rows, key=lambda r: r['total'])
        claims = [f"{r['reader']} + {r['dictionary']} + {r['stream']} = {r['total']}"
                  for r in rows]
        totals = [r['total'] for r in rows]
        value = winner['total']
        proof += f"\ntheorem {name}Accounting : " + ' ∧ '.join(claims) + " := by decide\n"
        proof += f"theorem {name}Minimum : {value} ∈ ({totals} : List Nat) ∧ "
        proof += f"∀ n ∈ ({totals} : List Nat), {value} ≤ n := by decide\n"
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/'Measured.lean'
        source.write_text(proof)
        subprocess.run(['lean', source], check=True)


if __name__ == '__main__':
    path = Path(sys.argv[1])
    if path.is_dir():
        results = {name: bench(path/name) for name in ('book1', 'obj2', 'pic')}
    else:
        results = json.loads(path.read_text())
    certify(results)
    print(json.dumps(results, indent=2))
