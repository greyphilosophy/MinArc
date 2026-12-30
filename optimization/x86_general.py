"""General encoder only. Lower bounded x86 byte kernels to existing V operations."""
from functools import lru_cache, partial

from . import bitpack, transforms as tr
from .semantic import Classes, Cost, expand


def _emulate(body, inputs, pairs=False):
    # Only constant, locally generated snippets reach the emulator. No input
    # byte, archive metadata or generated code is ever executed on the host.
    import unicorn as uc
    from unicorn import x86_const as reg
    from iced_x86 import Decoder
    base, src, dst = 0x10000, 0x20000, 0x50000
    prefix = b'\xac' + (bytes.fromhex('8a 16 48 ff c6') if pairs else b'')
    loop = prefix + bytes.fromhex(body) + b'\xaa'
    code = loop + bytes([0xe2, 254-len(loop)])
    ins = list(Decoder(64, code, ip=base))
    if any(i.is_invalid for i in ins) or ins[-1].near_branch_target != base:
        raise ValueError('invalid x86 kernel')
    count = len(inputs)//(2 if pairs else 1)
    vm = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_64)
    vm.mem_map(base, 4096, uc.UC_PROT_EXEC | uc.UC_PROT_READ)
    vm.mem_map(src, 131072, uc.UC_PROT_READ)
    vm.mem_map(dst, 65536, uc.UC_PROT_WRITE)
    vm.mem_write(base, code)
    vm.mem_write(src, inputs)
    for register,value in [(reg.UC_X86_REG_RCX,count),(reg.UC_X86_REG_RSI,src),
                           (reg.UC_X86_REG_RDI,dst)]:
        vm.reg_write(register,value)
    vm.emu_start(base,base+len(code),count=count*len(ins))
    if vm.reg_read(reg.UC_X86_REG_RDI)!=dst+count:
        raise ValueError('incomplete x86 kernel')
    return bytes(vm.mem_read(dst,count))


@lru_cache(maxsize=1)
def kernels():
    """Match complete truth tables before using a portable encoder fast path."""
    try:
        import unicorn
        from importlib.metadata import version
        if unicorn.__version__!='2.1.4' or version('iced-x86')!='1.22.0':
            raise ImportError
    except ImportError as exc:
        raise ValueError('install research/shortest_x86/requirements-search.txt for --x86-search') from exc
    ops = {}
    unary = ['f6 d0', '30 d2 '+'d0 e8 d0 d2 '*8+'88 d0',
             '88 c2 c0 fa 07 00 c0 30 d0', '88 c2 80 e2 01 f6 da d0 e8 30 d0',
             '88 c2 d0 ea 30 d0', '88 c2 d0 ea 30 d0 88 c2 c0 ea 02 30 d0 88 c2 c0 ea 04 30 d0']
    for body in unary:
        mapping = _emulate(body, bytes(range(256)))
        op = 16 + tr.TABLES.index(mapping)
        ops[op] = lambda data, table=mapping: data.translate(table)
    pairs = bytes(b for v in range(65536) for b in (v>>8,v&255))
    for body, offset in [('28 d0',0), ('30 d0',8)]:
        table = _emulate(body,pairs,True)
        expected = bytes(((i>>8)-(i&255) if not offset else (i>>8)^(i&255))&255
                         for i in range(65536))
        if table != expected:
            raise ValueError('lag kernel mismatch')
        for j in range(len(tr.LAGS)):
            op = offset+j
            ops[op] = partial(tr.step, op=op)
    if set(ops)!=set(tr.OPS):
        raise ValueError('incomplete V coverage')
    return ops


def ledger(header):
    return dict(prior_bytes=header,selected_bytes=header,proposed_bytes=header,
                pages=0,wins=0,evaluated=0,aliases=0)


def search_page(raw,ops,stats):
    # Use the unified frontier only for identical continuations. Beam
    # selection is heuristic and never establishes a global lower bound.
    best = (1+bitpack.quote(raw,len(raw))[0],b'',raw)
    beam = [(raw,b'')]
    seen = Classes()
    seen.offer(raw,Cost(0,0,0,0),b'')
    for depth in range(1,tr.MAX_DEPTH+1):
        proposals = []
        if best[0] <= 1+depth:
            break
        for slot,op in expand([beam,ops]):
            state,path = beam[slot]
            v = ops[op](state)
            program = path+bytes([op])
            stats['evaluated'] += 1
            if not seen.offer(v,Cost(depth,depth,0,0),program):
                stats['aliases'] += 1
                continue
            proposals.append((1+depth+bitpack.quote(v,len(v))[0],program,v))
        if not proposals:
            break
        proposals.sort()
        best = min(best,proposals[0])
        beam = [(v,p) for _,p,v in proposals[:4]]
    size,path,v = best
    packet = tr.record(v,path)
    if len(packet)!=size:
        raise ValueError('x86 page price mismatch')
    return packet


def choose(raw,incumbent,stats,frame):
    ops = kernels()
    candidate = bytearray(b'V')
    for pos in range(0,len(raw),bitpack.LIMIT):
        candidate.extend(search_page(raw[pos:pos+bitpack.LIMIT],ops,stats))
        stats['pages'] += 1
    stats['prior_bytes'] += frame+len(incumbent)
    stats['proposed_bytes'] += frame+len(candidate)
    stats['selected_bytes'] += frame+min(len(candidate),len(incumbent))
    if len(candidate)>=len(incumbent):
        return incumbent
    if tr.decode(candidate,len(raw))!=raw:
        raise ValueError('x86 candidate failed exact recovery')
    stats['wins'] += 1
    return bytes(candidate)
