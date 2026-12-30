"""Lossless x86 code records and conservative dependencies for trusted extents.

Addresses are virtual. Offsets into the supplied blob are start-inclusive and
end-exclusive. The caller establishes that this extent contains instructions.
No arbitrary bytes are executed. The optional Rattle check establishes strict
dispatch under Bridge.lean's profile. It proves no rewrite by itself.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import os

from iced_x86 import Decoder, FlowControl as Flow, Mnemonic, OpAccess, RegisterExt, RflagsBits
import encoding

FLAGS = sum(v for v in vars(RflagsBits).values() if type(v) is int)
# Only kill flags on a small set of unconditional scalar writers. A shift
# whose count may be zero, for example, must keep the incoming flags alive.
KILL = {Mnemonic.ADD, Mnemonic.SUB, Mnemonic.AND, Mnemonic.OR, Mnemonic.XOR,
        Mnemonic.INC, Mnemonic.DEC, Mnemonic.TEST, Mnemonic.CMP, Mnemonic.CLD}
READS = {OpAccess.READ, OpAccess.COND_READ, OpAccess.READ_WRITE, OpAccess.READ_COND_WRITE}
WRITES = {OpAccess.WRITE, OpAccess.COND_WRITE, OpAccess.READ_WRITE, OpAccess.READ_COND_WRITE}


@lru_cache(maxsize=1)
def _forms():
    return {row['id']: row['name'] for row in encoding.catalog()}


def _dependencies(records, insns):
    # Unknown edges and observable exits require all modeled flags. Calls,
    # syscalls and returns are barriers, not edges to guessed continuations.
    by_ip = {ins.ip: i for i, ins in enumerate(insns)}
    for rec, ins in zip(records, insns, strict=True):
        edges = []
        if not ins.is_invalid:
            if ins.flow_control == Flow.NEXT:
                edges = [ins.next_ip]
            elif ins.flow_control == Flow.CONDITIONAL_BRANCH:
                edges = [ins.next_ip, ins.near_branch_target]
            elif ins.is_jmp_short_or_near:
                edges = [ins.near_branch_target]
        rec['successors'] = edges
        rec['barrier'] = not edges or any(dst not in by_ip for dst in edges)
        rec['live_in'] = rec['live_out'] = 0
        # Preserve original accesses as well as full aliases. A partial
        # register write is a dependency, not necessarily a full definition.
        for name, kinds in [('reads', READS), ('writes', WRITES)]:
            rec[name] = sorted({RegisterExt.full_register(reg)
                                for reg, mode in rec['registers'] if mode in kinds})
        rec['flags_killed'] = (ins.rflags_written | ins.rflags_set | ins.rflags_cleared
                                if ins.mnemonic in KILL else 0)
    changed = True
    while changed:
        changed = False
        for rec in reversed(records):
            out = FLAGS if rec['barrier'] else 0
            for dst in rec['successors']:
                if dst in by_ip:
                    out |= records[by_ip[dst]]['live_in']
            incoming = (out & ~rec['flags_killed']) | rec['flags_read']
            if incoming != rec['live_in']:
                rec['live_in'] = incoming
                changed = True
            rec['live_out'] = out


def analyze(blob: bytes, start: int, end: int, base=0x400000, *,
            rattle=None, lean=None, details=False):
    """Audit [start,end). Pass Rattle's built library path to require dispatch."""
    if (type(blob) is not bytes or any(type(x) is not int for x in (start,end,base))
            or not 0 <= start < end <= len(blob) or not 0 <= base < (1 << 64)-end):
        raise ValueError('invalid code extent')
    code = blob[start:end]
    records = encoding.lift(code, base+start)
    if encoding.restore(records) != code:
        raise ValueError('code changed')
    _dependencies(records, list(Decoder(64, code, ip=base+start)))
    image_hash = sha256(blob).hexdigest()
    dispatched = 0
    if rattle is not None:
        import certified
        row = dict(offset=start, code=len(code), instructions=len(records), sha256=image_hash)
        dispatched = certified.audit(blob, row, lean or os.environ.get('RATTLE_LEAN','lean'), rattle)
        if dispatched != len(records):
            raise ValueError('partial Rattle audit')
    catalog = _forms()
    counts = Counter(rec['form'] for rec in records if rec['text'] is not None)
    unknown = [rec['address'] for rec in records if rec['text'] is None]
    forms = [dict(id=k, name=catalog.get(k), count=n, recognized=True,
                  rattle_dispatched=bool(dispatched), equivalence_proved=False)
             for k,n in sorted(counts.items())]
    out = dict(sha256=image_hash, offset=start, base=base, code=len(code),
               code_sha256=sha256(code).hexdigest(), catalog=len(catalog),
               instructions=len(records), recognized=len(records)-len(unknown),
               unknown=len(unknown), unknown_ips=unknown, distinct_forms=len(counts),
               rattle_dispatched=dispatched, unproved=len(records), forms=forms,
               live_flag_sites=sum(bool(x['live_out'] & x['flags_modified']) for x in records),
               barriers=sum(x['barrier'] for x in records),
               memory_sites=sum(bool(x['memory']) for x in records),
               register_sites=sum(bool(x['registers']) for x in records))
    if details:
        out['records'] = records
    return out
