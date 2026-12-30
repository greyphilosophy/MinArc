"""Backward arithmetic reachability under pinned forecasts and fixed side bytes."""
from hashlib import sha256
from pathlib import Path
import subprocess
from frontier import r

HERE = Path(__file__).resolve().parent
TRACE = '3d20ca152e1f37d311432bbc14c1447b386a7dff997bca486df8d3802b7efe76'
MAIN = '0a17d8d3a5e101ae3d4b1e2dc232e090994f026cd2a2974937e07e4511ed9932'
SIDE = 'b4893a908b05189a492c20b045236bf8bea7ae8f607adb6945c3f159ceec6125'


def exclude(main, side, forced):
    """Rule out every earlier byte boundary with a necessary prefix test."""
    full, rem = divmod(forced, 8)
    if len(side) < 4 or full != len(main)-1 or not rem:
        raise ValueError('unsupported prefix alignment')
    if side[:4] in main[:full]:
        raise ValueError('unresolved full overlap')
    tail = []
    for i in range(max(0, full-3), len(main)):
        width = forced-8*i
        a = int.from_bytes(main[i:], 'big') >> (8-rem)
        b = int.from_bytes(side[:len(main)-i], 'big') >> (8-rem)
        if a == b:
            raise ValueError('unresolved partial overlap')
        tail.append([i, width, a, b])
    return dict(four_byte_misses=max(0, full-3), partial_misses=tail)


def demo(workdir, trace, reference=None):
    """Use the complete Calgary tail from the supplied self-extracting image."""
    start = r.clock()
    w = Path(workdir).resolve()/'arithmetic'
    w.mkdir(exist_ok=True, parents=True)
    trace = Path(trace).resolve()
    if not reference:
        raise ValueError('supply a Calgary reference ELF')
    raw = Path(reference).read_bytes()
    main, side = raw[-521167:-23977], raw[-23977:-18275]
    if (sha256(trace.read_bytes()).hexdigest(), sha256(main).hexdigest(),
            sha256(side).hexdigest()) != (TRACE, MAIN, SIDE):
        raise ValueError('unexpected trace, arithmetic packet or side data')
    t = r.clock()
    subprocess.run(['g++', '-O3', '-std=c++17', HERE/'unified_payload.cpp',
                    '-o', 'range'], cwd=w, check=True)
    build = r.elapsed(t)

    def replay(candidate):
        t = r.clock()
        (w/'with_side').write_bytes(candidate+side)
        stats = subprocess.check_output(['./range', 'with_side', trace], cwd=w, text=True)
        if (w/'reencoded').read_bytes() != main:
            raise ValueError('control encode')
        return tuple(map(int,stats.split())), r.elapsed(t)

    (total, lo, hi, x), control = replay(main)
    if (total,lo,hi,x) != (3977547,584089589,2356186233,1073745671):
        raise ValueError('unexpected final interval')
    extra = total - 8*len(main)
    word = (main+side)[:(total+7)//8]
    last = int.from_bytes(word[-5:], 'big') >> (-total % 8)
    if last & 0xffffffff != x:
        raise ValueError('terminal interval crosses a forced-prefix boundary')
    ruled = exclude(main, side, total-32)
    # The last 3 bits of the forced prefix are in the final stored byte.
    # The final decoder register changes by the exact displacement.
    valid = [b for b in range(256) if lo <= x + ((b-main[-1]) << extra) <= hi]
    alt = valid[0]
    again, alternate = replay(main[:-1]+bytes([alt]))
    if again != (total,lo,hi,x+((alt-main[-1]) << extra)):
        raise ValueError('alternative register mismatch')
    t = r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true',HERE/'UnifiedPayload.lean'],
                   cwd=w, check=True)
    proof = r.elapsed(t)
    return dict(main=MAIN, side=SIDE, trace=TRACE, minimum=len(main),
                decisions=18022496, consumed_bits=total, fixed_side_bits=extra,
                register=x, interval=[lo,hi], forced_bits=total-32, excluded=ruled,
                valid_last_bytes=valid, original_last=main[-1], replayed_last=alt,
                build=build, control=control, alternate=alternate, proof=proof,
                timing=r.elapsed(start))
