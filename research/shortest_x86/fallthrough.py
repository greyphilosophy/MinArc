"""Marker-free, bounded x86-64 body search. Never run a guest natively.

The chosen VM has no return marker. Success means the instruction pointer
is exactly one past the immutable image, and the sequential output log
equals the target. Any address inside the image can be a branch destination,
including the interior of a previous instruction. Instructions cannot be
fetched across the image end. The VM has a private 64 KiB stack and three
disjoint regions of at most 16 MiB each. RAX and other general registers
start at zero except RSI=code, RDI=output, RSP=stack end and RCX=target
length. RFLAGS=2. See decode() for the machine's explicit opcode contract.

One fuel unit per guest instruction, including repeated string operations.
REP is a bounded macro step limited to the remaining output, never a CPU
time estimate. Decoder errors and forms outside this deterministic VM trap.
Unicorn disagreement or a backend failure stays OPEN. The cost is raw code
plus inline data. The caller and emulator are not in the byte objective.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import time

from iced_x86 import (Decoder, FlowControl as F, InstructionInfoFactory,
                      MemorySizeExt, OpAccess as A)
import unicorn as uc
from unicorn import x86_const as reg
from general_unicorn import safe, BASE, OUT, STACK, STACK_SIZE

PROFILE='fallthrough-intel-scalar-v1'
LIMIT=OUT-BASE
INFO=InstructionInfoFactory()
READ_ONLY={A.READ,A.COND_READ,A.NO_MEM_ACCESS}
REPEAT={bytes([prefix,op]):('copy' if op<170 else 'fill',1 if op%2==0 else 4)
        for prefix in (242,243) for op in (164,165,170,171)}


def check_version():
    if version('iced-x86')!='1.22.0' or uc.__version__!='2.1.4':
        raise ValueError('requires iced-x86 1.22.0 and Unicorn 2.1.4')


def decode(ins,raw):
    """Whitelist direct scalar flow, ordinary integer and string instructions.

    safe() only permits scalar registers and an explicit integer/memory
    operation set, including stack PUSH/POP. No syscall or host I/O. No
    indirect branch, trap handler, special register or self-modification.
    This VM treats F2 and F3 before the four bare MOVS/STOS opcodes as
    count-controlled repetition. Other prefixed repeats are unavailable.
    """
    if ins.is_invalid:return 'invalid',0
    if raw in REPEAT:
        kind,size=REPEAT[raw]
        if not ins.is_string_instruction or ins.len!=2 or MemorySizeExt.size(ins.memory_size)!=size:
            raise ValueError('inconsistent REP metadata')
        return kind,size
    if not safe(ins):return 'outside-isa',0
    flow=ins.flow_control
    if flow not in (F.NEXT,F.UNCONDITIONAL_BRANCH,F.CONDITIONAL_BRANCH):
        return 'outside-flow',0
    writes=[m for m in INFO.info(ins).used_memory() if m.access not in READ_ONLY]
    if flow!=F.NEXT:
        if writes:raise ValueError('direct branch writes memory')
        return 'branch',0
    if not writes:return 'next',0
    size=MemorySizeExt.size(writes[0].memory_size)
    if len(writes)!=1 or not 1<=size<=8:return 'outside-write',0
    return 'next',size


@lru_cache(maxsize=256)
def one(op):
    bs=bytes([op])
    ins=Decoder(64,bs,ip=BASE).decode()
    tag,size=decode(ins,bs)
    if tag in ('copy','fill','branch') or ins.len!=1:
        raise ValueError('single-byte control-flow premise')
    return tag,size


def short(code,target,fuel):
    """Prove a miss using all possible instruction starts in at most two bytes.

    Offset one either traps or falls through. At offset zero a two-byte
    direct branch is write-free. Even if taken back to itself forever it
    can deliver at most one single-byte instruction's writes at offset one.
    This also covers overlapping branch destinations. No linear sweep
    assumption and no bound on branch iterations are needed.
    """
    n=len(code)
    if n>2:raise ValueError('short footprint')
    if not n:return ('no','empty') if target else ('yes','empty')
    if not fuel:return 'no','fuel'
    tail,width=one(code[-1])
    if n==1:
        kind,size,length=tail,width,1
    else:
        ins=Decoder(64,code,ip=BASE).decode()
        length=ins.len
        kind,size=decode(ins,code[:length])
    if kind not in ('branch','next','copy','fill'):return 'no',kind
    if kind in ('copy','fill'):
        # For two-byte code the repeated operation must be at entry.
        if length!=2 or n!=2:raise ValueError('REP footprint')
        if not target:return 'yes','rep-empty'
        if size!=1:return 'no','rep-overflow'
        if kind=='copy':
            if len(target)>n:return 'no','rep-source'
            return ('yes','rep-copy') if code[:len(target)]==target else ('no','rep-copy-miss')
        return ('no','rep-zero-miss') if any(target) else ('yes','rep-fill')
    if kind=='branch':
        if size!=0 or length!=2:raise ValueError('branch footprint')
        if len(target)>width:return 'no','branch-bound'
    elif length==1 and n==2:
        if tail!='next':return 'no','second-trap'
        if len(target)>size+width:return 'no','pair-bound'
    elif len(target)>size:return 'no','single-bound'
    return None


REGISTERS=tuple(getattr(reg,'UC_X86_REG_'+name) for name in
                'RAX RBX RCX RDX RSI RDI RSP RBP R8 R9 R10 R11 R12 R13 R14 R15 RIP EFLAGS'.split())


class Repetition:
    """Brent cycle detection. Store one complete checkpoint, never a digest.

    The chosen scalar VM leaves no other mutable guest state. The immutable
    code and target are fixed. The output buffer is the already matched
    prefix and a zero suffix. An unknown backend transition stops the run.
    """
    def __init__(self):
        self.reference=None
        self.power=1
        self.distance=0

    def seen(self,vm,out,undef):
        state=(tuple(vm.reg_read(r) for r in REGISTERS),out,undef,
               bytes(vm.mem_read(STACK,STACK_SIZE)))
        if self.reference is None:
            self.reference=state
            return False
        self.distance+=1
        if self.reference==state:return True
        if self.distance==self.power:
            self.reference=state
            self.power*=2
            self.distance=0
        return False


def execute(code,target,fuel,*,until_repeat=False):
    """Step the isolated VM. Decode before dispatch and never call outside it."""
    check_version()
    if not 0<=len(code)<=LIMIT or not 0<=len(target)<=LIMIT or fuel<0:
        raise ValueError('VM limits')
    if not code:return ('no','length') if target else ('yes','fallthrough')
    if not fuel:return ('open','budget') if until_repeat else ('no','fuel')
    cycles=Repetition() if until_repeat else None
    unknown=('open','backend')
    mu=uc.Uc(uc.UC_ARCH_X86,uc.UC_MODE_64)
    page=lambda n:max(4096,(n+4095)&~4095)
    mu.mem_map(BASE,page(len(code)),uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    mu.mem_write(BASE,code)
    mu.mem_map(OUT,page(len(target)),uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    mu.mem_map(STACK,STACK_SIZE,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    for r,v in [(reg.UC_X86_REG_RIP,BASE),(reg.UC_X86_REG_RDI,OUT),
                (reg.UC_X86_REG_RSI,BASE),(reg.UC_X86_REG_RCX,len(target)),
                (reg.UC_X86_REG_RSP,STACK+STACK_SIZE),(reg.UC_X86_REG_EFLAGS,2)]:
        mu.reg_write(r,v)
    out=undef=seen=0
    failure=None

    def dispatch(m,address,size,_):
        nonlocal seen,failure
        seen+=1
        if address!=ip or size!=ins.len or seen!=1:
            failure=unknown
            m.emu_stop()

    def memory(m,access,address,size,value,_):
        nonlocal out,failure
        if STACK<=address and address+size<=STACK+STACK_SIZE:return
        if access==uc.UC_MEM_READ:
            if BASE<=address and address+size<=BASE+len(code):return
            if OUT<=address and address+size<=OUT+out:return
            failure='no','read'
        elif address==OUT+out and out+size<=len(target):
            if size>8 or out+size>start+width:
                failure=unknown
            elif value & ((1<<(8*size))-1)!=int.from_bytes(target[out:out+size],'little'):
                failure='no','prefix'
            else:
                out+=size
                return
        else:
            failure='no','write'
        m.emu_stop()

    mu.hook_add(uc.UC_HOOK_CODE,dispatch)
    mu.hook_add(uc.UC_HOOK_MEM_READ|uc.UC_HOOK_MEM_WRITE,memory)
    while True:
        ip=mu.reg_read(reg.UC_X86_REG_RIP)
        pc=ip-BASE
        if pc==len(code):
            if out!=len(target):return 'no','length'
            if out and bytes(mu.mem_read(OUT,out))!=target:return unknown
            return 'yes','fallthrough'
        if not 0<=pc<len(code):return 'no','fetch'
        if cycles and cycles.seen(mu,out,undef):return 'no','cycle'
        if not fuel:return ('open','budget') if until_repeat else ('no','fuel')
        fuel-=1
        ins=Decoder(64,code[pc:pc+15],ip=ip).decode()
        kind,width=decode(ins,code[pc:pc+ins.len])
        if kind not in ('copy','fill','next','branch'):return 'no',kind
        if ins.rflags_read&undef:return 'no','undefined-flag'
        undef=(undef&~ins.rflags_modified)|ins.rflags_undefined
        if kind in ('copy','fill'):
            count=mu.reg_read(reg.UC_X86_REG_RCX)
            total=count*width
            if total:
                dst=mu.reg_read(reg.UC_X86_REG_RDI)
                down=bool(mu.reg_read(reg.UC_X86_REG_EFLAGS)&1024)
                if dst!=OUT+out or total>len(target)-out or (down and count>1):
                    return 'no','rep-order'
                delta=-total if down else total
                if kind=='copy':
                    source=mu.reg_read(reg.UC_X86_REG_RSI)
                    if not BASE<=source<=BASE+len(code)-total:return 'no','rep-source'
                    buf=code[source-BASE:source-BASE+total]
                    mu.reg_write(reg.UC_X86_REG_RSI,source+delta)
                else:
                    buf=mu.reg_read(reg.UC_X86_REG_RAX).to_bytes(8,'little')[:width]*count
                if target[out:out+total]!=buf:return 'no','prefix'
                mu.mem_write(dst,buf)
                out+=total
                mu.reg_write(reg.UC_X86_REG_RDI,dst+delta)
                mu.reg_write(reg.UC_X86_REG_RCX,0)
            mu.reg_write(reg.UC_X86_REG_RIP,ip+ins.len)
            continue
        start=out
        seen=0
        try:mu.emu_start(ip,0,count=1)
        except uc.UcError:
            # A recognized guest memory fault or divide exception traps.
            # Unsupported execution by this backend remains open.
            return unknown
        if failure:return failure
        if seen!=1:return unknown
        if kind=='next' and mu.reg_read(reg.UC_X86_REG_RIP)!=ip+ins.len:return unknown


def solve(target,*,max_bytes=2,fuel=64,trials=65793,seed=None,until_repeat=False):
    """Enumerate length-first. A witness only cuts off equal/larger costs."""
    return _enumerate(target,max_bytes,fuel,trials,seed,0,until_repeat=until_repeat)


def _enumerate(target,max_bytes,fuel,trials,seed,minimum,*,until_repeat=False):
    # The inventory prepass can discharge complete length intervals. The
    # public raw solver always starts at zero. Never accept user lower bounds.
    check_version()
    if (type(target)!=bytes or len(target)>LIMIT or type(max_bytes)!=int
            or not 0<=max_bytes<=LIMIT or any(type(x)!=int or x<0 for x in (fuel,trials))):
        raise ValueError('search bounds')
    begin=time.monotonic(),time.process_time()
    layers=[]
    lower=max_bytes+1
    count=0
    witness=None
    if seed is not None:
        if len(seed)>max_bytes or execute(seed,target,fuel,until_repeat=until_repeat)[0]!='yes':
            raise ValueError('witness outside the VM contract or byte bound')
        witness=seed
        lower=len(seed)
    for n in range(minimum,max_bytes+1 if witness is None else len(witness)):
        reasons=Counter()
        attempted=emulated=unresolved=0
        for k in range(min(256**n,trials-count)):
            code=k.to_bytes(n,'big')
            result=short(code,target,fuel) if n<=2 and (fuel or not until_repeat) else None
            if result is None:
                emulated+=1
                result=execute(code,target,fuel,until_repeat=until_repeat)
            verdict,reason=result
            attempted+=1
            count+=1
            reasons[reason]+=1
            if verdict=='open':
                unresolved+=1
                lower=min(lower,n)
            elif verdict=='yes':
                witness=code
                lower=min(lower,n)
                break
        layers.append(dict(size=n,examined=attempted,unknown=unresolved,
                           emulated=emulated,reasons=dict(sorted(reasons.items()))))
        if attempted<256**n:
            lower=min(lower,n)
            break
        if witness is not None and len(witness)==n:break
    if witness is not None and execute(witness,target,fuel,until_repeat=until_repeat)[0]!='yes':
        raise ValueError('witness replay')
    upper=len(witness) if witness is not None else None
    return dict(profile=PROFILE,fuel=fuel,max_bytes=max_bytes,examined=count,skipped_below=minimum,
                budget_exhaustion='open' if until_repeat else 'trap',
                bytes=len(target),target=sha256(target).hexdigest(),layers=layers,
                lower=lower,upper=upper,optimal=upper is not None and lower==upper,
                excluded_through_bound=lower>max_bytes,
                witness=witness.hex() if witness is not None else None,
                timing=dict(wall_s=round(time.monotonic()-begin[0],6),cpu_s=round(time.process_time()-begin[1],6)))


def demo(calgary):
    return dict(calgary=solve(calgary,until_repeat=True),
                one=solve(b'\x01',seed=b'\x91\xaa',fuel=2,until_repeat=True),
                cycle=execute(bytes.fromhex('ebfe'),b'x',1,until_repeat=True),
                pending=execute(bytes.fromhex('91aa'),b'\1',1,until_repeat=True))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group(required=True)
    src.add_argument('target',nargs='?',help='hexadecimal output')
    src.add_argument('--file',type=Path,help='file containing the desired output')
    p.add_argument('--max-bytes',type=int,default=2)
    p.add_argument('--fuel',type=int,default=64)
    p.add_argument('--trials',type=int,default=65793)
    p.add_argument('--until-repeat',action='store_true',
                   help='use exact cycle rejection and keep budget exhaustion open')
    p.add_argument('--seed',type=bytes.fromhex,help='incumbent body as hex bytes')
    args=p.parse_args()
    data=args.file.read_bytes() if args.file else bytes.fromhex(args.target)
    print(json.dumps(solve(data,max_bytes=args.max_bytes,fuel=args.fuel,trials=args.trials,seed=args.seed,until_repeat=args.until_repeat),indent=2))
