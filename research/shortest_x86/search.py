"""Bounded search over a small x86-64 grammar. Never execute input as native code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zlib

COPY = bytes.fromhex('f3 a4 c3')
RET = b'\xc3'
STORE = b'\xaa'
INC = b'\xfe\xc0'
DEC = b'\xfe\xc8'
MOV = tuple(bytes((0xb0, i)) for i in range(256))
MASK = (1 << 64)-1


def instructions(pc, starts, room):
    if room >= 1:
        yield STORE
    if room >= 2:
        yield INC
        yield DEC
        # Only backward or self LOOP, to an instruction boundary.
        for target in (*starts, pc):
            distance = pc+2-target
            if distance <= 128:
                yield bytes((0xe2, 256-distance))
        yield from MOV


def replay(code, n, fuel, *, alu=None):
    """Return output only on exact-length RET within the step budget."""
    if code.startswith(COPY):
        return code[3:] if len(code)==n+3 and fuel>=n+2 else None
    if not code.endswith(RET):
        return None
    pc = 0
    starts = set()
    while pc < len(code)-1:
        starts.add(pc)
        op = code[pc]
        if op == 0xaa:
            pc += 1
            continue
        if pc+2 >= len(code):
            return None
        arg = code[pc+1]
        if op == 0xe2:
            if arg < 128 or pc+2+arg-256 not in starts:
                return None
        elif alu is not None:
            if code[pc:pc+2] not in alu:
                return None
        elif op != 0xb0 and not (op == 0xfe and arg in (192,200)):
            return None
        pc += 2
    pc = al = 0
    count = n
    out = bytearray()
    for _ in range(fuel):
        op = code[pc]
        if op == 0xc3:
            return bytes(out) if len(out)==n else None
        if op == 0xaa:
            if len(out)==n:
                return None
            out.append(al)
            pc += 1
        else:
            arg = code[pc+1]
            pc += 2
            if alu is not None and op != 0xe2:
                al = alu[code[pc-2:pc]](al)
            elif op == 0xb0:
                al = arg
            elif op == 0xfe:
                al = (al + (1 if arg==192 else -1)) & 255
            else:
                count = (count-1) & MASK
                if count:
                    pc += arg-256
    return None


def layer(size):
    # Iterative depth-first enumeration. Reserve the final byte for RET.
    stack = [iter([b''])]
    prefix = bytearray()
    starts = []
    while stack:
        op = next(stack[-1], None)
        if op is None:
            stack.pop()
            if starts:
                del prefix[starts.pop():]
            continue
        if op:
            starts.append(len(prefix))
            prefix.extend(op)
        room = size-1-len(prefix)
        if not room:
            yield bytes(prefix)+RET
            if starts:
                del prefix[starts.pop():]
        else:
            stack.append(instructions(len(prefix), tuple(starts), room))


def solve(data, champion=None, fuel=None, trials=100000, ceiling=None):
    n = len(data)
    fuel = max(64,3*n+2) if fuel is None else fuel
    if fuel<n+2 or trials<0 or (ceiling is not None and ceiling<0):
        raise ValueError('need fuel >= input length + 2 and nonnegative search limits')
    winner = COPY+data
    if champion is not None:
        if replay(champion,n,fuel)!=data:
            raise ValueError('incumbent did not reproduce this input under this budget')
        if len(champion)<len(winner):
            winner = champion
    cap = min(len(winner)-1, ceiling if ceiling is not None else len(winner)-1)
    lower = 1
    tested = 0

    def report():
        if replay(winner,n,fuel)!=data:
            raise RuntimeError('winner failed replay')
        return dict(profile='tiny64-v1', input_sha256=sha256(data).hexdigest(),
                    output_length=n, fuel=fuel, literal_bytes=n+3,
                    raw_deflate_reference=len(zlib.compress(data,9,-15)),
                    search_through=cap, tested=tested, lower=lower, upper=len(winner),
                    optimal=lower==len(winner), hex=winner.hex())

    for size in range(1,cap+1):
        for code in layer(size):
            if tested==trials:
                return report()
            tested += 1
            if replay(code,n,fuel)==data:
                winner = code
                return report()
        lower = size+1
    return report()


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--champion',type=Path)
    p.add_argument('--save',type=Path)
    p.add_argument('--fuel',type=int)
    p.add_argument('--trials',type=int,default=100000)
    p.add_argument('--ceiling',type=int)
    args = p.parse_args()
    try:
        r = solve(args.source.read_bytes(),args.champion.read_bytes() if args.champion else None,
                  args.fuel,args.trials,args.ceiling)
        if args.save:
            with args.save.open('xb') as out:
                out.write(bytes.fromhex(r.pop('hex')))
        print(json.dumps(r))
    except (ValueError,OSError) as exc:
        p.error(str(exc))
