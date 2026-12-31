"""Costed arithmetic search over the context-rank mask reader."""
from collections import Counter
from hashlib import sha256
from struct import pack_into, unpack_from
from pathlib import Path
import json
import time

SOURCE = '05837fb605d4fa305a7e347b47bdee2dc2b1ee9f8f493c58fb44bdca0ddba156'


def symbols(buf, mode=None, scale=1, bias=0):
    it = iter(buf)
    result = []
    for t in it:
        stop = t & 1
        rank = t // 2
        if mode is None and rank == 32:
            value, stop = next(it), 1-stop
        else:
            if mode != 'unsigned' and rank >= 64:
                rank -= 128
            if mode and not rank:
                rank = next(it)
            value = (scale*rank+bias) % 256
        result.append((value, stop))
    return result


def expressions(depth):
    # LEA applies x -> k*x+r modulo 256 without changing carry.
    yield 1, 0, b''
    if depth:
        for k, r, program in expressions(depth-1):
            for m, sib in [(1, None), (3, 64), (5, 128), (9, 192)]:
                for d in range(256):
                    if sib is None:
                        op = bytes([141, 64, d])
                    else:
                        op = bytes([141, 68, sib, d]) if d else bytes([141, 4, sib])
                    yield k*m % 256, (m*r+d) % 256, program+op


def loop(mode, program):
    shift = 248 if mode == 'signed' else 232
    code = bytes.fromhex('48c12708ac') + bytes([208, shift, 117, 1, 172])
    code += program + bytes.fromhex('8807')
    code += bytes([115, 254-len(code)]) + bytes.fromhex('83c708')
    return code + bytes([226, 254-len(code)])


def solve(b):
    if sha256(b).hexdigest() != SOURCE:
        raise ValueError('expected context-rank Calgary control')
    rows = symbols(b[1004:1089])
    theorem = Path(__file__).with_name('Weighted.lean').read_text()
    if 'def digits : List Nat := '+str([x for x, _ in rows]) not in theorem.splitlines():
        raise ValueError('certificate digits')
    counts = Counter(x for x, _ in rows)
    programs = {}
    total = 0
    for k, r, op in expressions(2):
        total += 1
        key = (k, r)
        if key not in programs or len(op) < len(programs[key]):
            programs[key] = op
    best = (len(b),)
    pruned = 0
    table = []
    for (k, r), op in programs.items():
        # Every rank uses a byte. Even the ideal zero-miss program
        # cannot recover overhead above the incumbent's remaining budget.
        floor = len(b)-113+19+len(rows)
        if floor+len(op) >= best[0]:
            pruned += 2
            continue
        inv = pow(k, -1, 256)
        for mode in ('signed', 'unsigned'):
            def direct(z):
                return 0 < z < 128 if mode == 'unsigned' else 0 < z < 64 or z >= 192
            misses = sum(n for x, n in counts.items() if not direct((x-r)*inv % 256))
            code = loop(mode, op)
            size = len(rows)+misses
            if size > 107:
                continue
            price = len(b)-113+len(code)+size
            table.append((len(code), misses))
            if price < best[0]:
                best = price, mode, k, r, op
    price, mode, k, r, op = best
    code = loop(mode, op)
    digits = bytearray()
    for x, end in rows:
        z = (x-r)*pow(k, -1, 256) % 256
        if (0 < z < 128 if mode == 'unsigned' else 0 < z < 64 or z >= 192):
            digits.append(2*z % 256 + end)
        else:
            digits.extend([end, z])
    if symbols(digits, mode, k, r) != rows:
        raise ValueError('round trip')
    delta = len(code)-28
    shift = price-len(b)
    out = bytearray(b)
    out[1004:1089] = digits
    out[246:274] = code
    for off, step in [(234, delta), (0x333, shift), (0x393, shift)]:
        pack_into('<I', out, off if off < 246 else off+delta, unpack_from('<I', b, off)[0]+step)
    for off in (0x115, 0x130):
        out[off+delta] += len(digits)-85
    for off in (96, 104):
        pack_into('<Q', out, off, unpack_from('<Q', b, off)[0]+shift)
    if len(out) != price or out[1089+shift:] != b[1089:]:
        raise ValueError('layout')
    return bytes(out), dict(bytes=price, sha256=sha256(out).hexdigest(), mode=mode,
        scale=k, bias=r, op=op.hex(), loop=len(code), digits=len(digits),
        expressions=total, maps=len(programs), priced=len(table), pruned=pruned, defect=price-floor,
        min_misses={n:min(m for c,m in table if c==n) for n in sorted(set(c for c,m in table))})


def benchmark(reference, output, replay=False):
    t, w = time.process_time(), time.monotonic()
    image, report = solve(Path(reference).read_bytes())
    with Path(output).open('xb') as f:
        f.write(image)
    report.update(cpu=time.process_time()-t, wall=time.monotonic()-w)
    if replay:
        report['native'] = verify(image)
    print(json.dumps(report, indent=2))


def verify(image):
    import resource
    import subprocess
    import tempfile
    if sha256(image).hexdigest() != '7de021d8cce136ff796767e7baa7787640f54272a3c5f32601380f51c5b33ee5':
        raise ValueError('unrecognized executable')
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp).resolve() / 'winner'
        exe.write_bytes(image)
        exe.chmod(0o700)
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.monotonic()
        raw = subprocess.check_output([exe], cwd=tmp, env={})
        wall = time.monotonic()-start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
    check(raw)
    return dict(wall=wall, user=after.ru_utime-before.ru_utime,
                system=after.ru_stime-before.ru_stime, sha256=sha256(raw).hexdigest())


def check(raw):
    manifest = Path(__file__).resolve().parents[1] / 'round15.json'
    members = json.loads(manifest.read_text())['verified']['members']
    pos = 0
    for m in members:
        end = pos+m['size']
        if pos != m['offset'] or sha256(raw[pos:end]).hexdigest() != m['sha256']:
            raise ValueError(m['name'])
        pos = end
    if len(members) != 14 or len(raw) != pos or pos != 3141622:
        raise ValueError('length')
