"""Length-ordered raw x86-64 search. No candidate is ever executed natively.

Profile: immutable code at a fixed base, entry at offset 0, RAX=0,
RCX=output length, DF=0, RSI points at offset 3 and RDI at the output.
Only an unprefixed C3 at an executed boundary is the success sentinel.
The output log must equal the target, in increasing order, without rewrites.
The optional tape profile accepts emissions only by STOS/MOVS instructions.
The optional strict profile uses Intel iced-x86 1.22.0 boundaries and
write metadata, no I/O, separate stack, and all exceptions trap.
Unsupported semantics stay open, including any unknown writers in raw mode.
One step per instruction plus one per REP iteration. Fuel is a contract,
not a processor-cycle estimate. The cost excludes an external runner.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import argparse
import json
import time

from iced_x86 import Decoder, Code
from search import MASK

PROFILE='raw-long64-v1'
# Disjoint consecutive byte ranges, grouped by required-byte category.
RANGES=((0,164,0),(164,166,2),(166,170,0),(170,172,2),
        (172,195,0),(195,196,1),(196,256,0))


def ways(n,need):
    """Count all suffixes containing each missing class by inclusion-exclusion."""
    if n<0 or need not in range(4):raise ValueError('suffix')
    return ((1 << (8*n)) - (255**n if need&1 else 0)
            - (252**n if need&2 else 0) + (251**n if need==3 else 0))


def unrank(n,need,rank):
    """Lexicographic by length and bytes. Retains interior branches and inline data."""
    if not 0<=rank<ways(n,need):raise ValueError('rank')
    prefix=bytearray()
    for left in range(n-1,-1,-1):
        for lo,hi,seen in RANGES:
            each=ways(left,need & ~seen)
            block=each*(hi-lo)
            if rank>=block:
                rank-=block
            else:
                index,rank=divmod(rank,each)
                prefix.append(lo+index)
                need &= ~seen
                break
    if need or rank:raise RuntimeError('unranking')
    return bytes(prefix)


STRICT='intel-iced-1.22.0-user-v1'


@lru_cache(maxsize=1)
def _short_table():
    """Necessary output classification, exhaustively checked at x C3.

    The immutable image is the only fetchable memory. Intel default
    iced 1.22.0 long-mode boundaries define validity in this profile.
    Invalid/truncated instructions, exceptions, privileged transitions,
    port I/O and fetching outside the image are failures. There is no
    initial stack content reachable above RSP. Pushing writes only the
    separate private stack. The initial code byte at offset 3 is outside
    every two-byte program. Memory-write metadata is a trusted input.
    """
    from iced_x86 import (DecoderError, FlowControl as F, InstructionInfoFactory,
                          MemorySizeExt, Mnemonic as M, OpAccess as A, Register as R)
    if version('iced-x86')!='1.22.0':raise ValueError('strict decoder version')
    factory=InstructionInfoFactory()
    direct={0x6c:M.INSB,0x6d:M.INSD,0xa4:M.MOVSB,0xa5:M.MOVSD,0xaa:M.STOSB,0xab:M.STOSD}
    classes=[]
    flows=Counter()
    for op in range(256):
        dec=Decoder(64,bytes([op,195]))
        x=dec.decode()
        accesses=list(factory.info(x).used_memory())
        writers=[m for m in accesses if m.access not in (A.READ,A.COND_READ,A.NO_MEM_ACCESS)]
        if x.is_invalid:
            if writers or x.flow_control!=F.EXCEPTION:
                raise ValueError('unexpected invalid form')
            classes.append({DecoderError.NO_MORE_BYTES:'truncated',
                            DecoderError.INVALID_INSTRUCTION:'invalid'}[dec.last_error])
            flows['invalid']+=1
            continue
        if x.len not in (1,2):raise ValueError('unexpected decode width')
        if x.flow_control==F.NEXT:
            if x.len==1:
                stop=dec.decode()
                if stop.code!=Code.RETNQ or stop.len!=1:raise ValueError('missing sentinel')
            flows['next']+=1
        elif x.flow_control in (F.CONDITIONAL_BRANCH,F.UNCONDITIONAL_BRANCH):
            if x.len!=2 or x.near_branch_target!=(-59 & MASK):
                raise ValueError('branch can reach another position')
            flows['out_of_image_branch']+=1
        elif x.flow_control==F.RETURN:
            # Only entry C3 itself can succeed, with empty output.
            # Prefixed/far returns require a return address above the stack.
            if not any(m.base==R.RSP and m.displacement==0 and m.access==A.READ
                       for m in accesses):raise ValueError('unknown return')
            flows['return']+=1
        elif x.flow_control==F.INTERRUPT:flows['interrupt']+=1
        else:raise ValueError('unsupported control flow')
        if not writers:
            classes.append('no_write')
            continue
        if len(writers)!=1 or x.flow_control!=F.NEXT:
            raise ValueError('unknown writer')
        m=writers[0]
        size=MemorySizeExt.size(m.memory_size)
        if m.access!=A.WRITE or m.index!=R.NONE:raise ValueError('unexpected write')
        if (m.segment,m.base,m.displacement,size)==(R.SS,R.RSP,(-8 & MASK),8):
            if x.mnemonic not in (M.PUSH,M.PUSHFQ):raise ValueError('stack form')
            classes.append('private_push')
        else:
            if ((m.segment,m.base,m.displacement,size)!=(R.ES,R.RDI,0,4 if op&1 else 1)
                or x.len!=1 or direct.get(op)!=x.mnemonic):
                raise ValueError('unknown output writer')
            if op in (0xa4,0xa5) and not any(z.base==R.RSI and z.access==A.READ
                                             for z in accesses):
                raise ValueError('copy source')
            classes.append({0x6c:'forbidden_io',0x6d:'forbidden_io',0xa4:'source_outside',
                            0xa5:'source_outside',0xaa:'zero_byte',0xab:'zero_dword'}[op])
    if {op for op,k in enumerate(classes) if k in ('zero_byte','zero_dword')}!={170,171}:
        raise ValueError('writer partition')
    return tuple(classes),tuple(sorted(flows.items()))


def strict_audit():
    classes,flows=_short_table()
    return dict(profile=STRICT,first_bytes=len(classes),flows=dict(flows),
                cases=dict(Counter(classes)),emitters=['aa','ab'],sha256=_digest(classes))


def evaluate(code,target,fuel,*,unicorn=False,tape=False,strict=False):
    """Return yes/no/open and the decisive reason. Reads raw bytes as data."""
    if strict and target and len(code)==2 and code[1]==195:
        kind=_short_table()[0][code[0]]
        if kind not in ('zero_byte','zero_dword'):
            return 'no','strict-'+kind
    initial_fuel=fuel
    pc=rax=out=0
    rcx=len(target)
    src=3
    visited=set()
    while fuel:
        if not 0<=pc<len(code):return 'no','fetch'
        state=pc,rax,rcx,out,src
        # Only deterministic modeled steps can have been followed to this point.
        # Unmodeled reads of flags and registers terminate as OPEN before a merge.
        if state in visited:return 'no','cycle'
        visited.add(state)
        fuel-=1
        a=code[pc]
        if a==0xc3:
            return ('yes','return') if out==len(target) else ('no','length')
        if a in (0x90,0xfc):
            pc+=1
            continue
        if a==0x91: # XCHG EAX, ECX zero-extends both results
            rax,rcx=rcx&0xffffffff,rax&0xffffffff
            pc+=1
            continue
        if a in (0x98,0xf8,0xf9,0xf5):
            if a==0x98: # CWDE
                rax=((rax&0x7fff)-(rax&0x8000))&0xffffffff
            pc+=1
            continue
        if a in (0xb8,0xb9,0xe9) and pc+5<=len(code):
            val=int.from_bytes(code[pc+1:pc+5],'little',signed=a==0xe9)
            pc+=5
            if a==0xb8:rax=val
            elif a==0xb9:rcx=val
            else:pc+=val
            continue
        if pc+1<len(code):
            b=code[pc+1]
            if a in (0xeb,0xe2,0xe3): # JMP, LOOP and JRCXZ
                if a==0xe2:rcx=(rcx-1)&MASK
                pc+=2
                if a==0xeb or (a==0xe2 and rcx) or (a==0xe3 and not rcx):
                    pc+=b if b<128 else b-256
                continue
            if a in (0x04,0x0c,0x24,0x2c,0x34,0xb0):
                v={4:rax+b,12:rax|b,36:rax&b,44:rax-b,52:rax^b,176:b}[a]
                rax=(rax&~255)|(v&255)
                pc+=2
                continue
            if a==0xfe and b in (0xc0,0xc8):
                rax=(rax&~255)|((rax+(1 if b==0xc0 else -1))&255)
                pc+=2
                continue
            if (a,b) in ((0xf6,0xd0),(0xf6,0xd8),(0xd0,0xc0),(0xd0,0xc8),
                          (0xd0,0xe0),(0xd0,0xe8),(0xd0,0xf8)):
                al = rax & 255
                v = {0xd0:~al, 0xd8:-al, 0xc0:(al<<1)|(al>>7),
                     0xc8:(al>>1)|(al<<7), 0xe0:al<<1, 0xe8:al>>1,
                     0xf8:(al>>1)|(al&128)}[b]
                rax = (rax & ~255) | (v & 255)
                pc += 2
                continue
            if a in (0x31,0x29) and b==0xc0:
                rax=0
                pc+=2
                continue
        rep=a==0xf3
        pos=pc+int(rep)
        if pos<len(code) and code[pos] in (0xa4,0xa5,0xaa,0xab):
            op=code[pos]
            count=rcx if rep else 1
            width=4 if op&1 else 1
            size=count*width
            if rep and count>fuel:return 'no','fuel'
            if out+size>len(target):return 'no','overflow'
            if op in (0xa4,0xa5):
                if size and src+size>len(code):return 'no','source'
                value=code[src:src+size]
                src+=size
            else:
                value=rax.to_bytes(8,'little')[:width]*count
            if target[out:out+size]!=value:return 'no','prefix'
            if rep:
                fuel-=count
                rcx=0
            out+=size
            pc=pos+1
            continue
        if unicorn:
            from general_unicorn import emulate
            return emulate(code,target,initial_fuel,tape)
        ins=Decoder(64,code[pc:pc+15]).decode()
        return 'open','unknown-decode' if ins.is_invalid else 'unmodeled'
    return 'no','fuel'


def _digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def solve(target,*,max_bytes,fuel,trials,checkpoint=None,tape=False,unicorn=False,strict=False):
    if (not isinstance(target,bytes) or type(tape)!=bool or type(strict)!=bool or
        any(type(x)!=int or x<0 for x in (max_bytes,fuel,trials))):
        raise ValueError('target or budget')
    need=3 if target and tape else 1
    contract=dict(machine=PROFILE,source=sha256(Path(__file__).read_bytes()).hexdigest(),
                  decoder=version('iced-x86'),target=sha256(target).hexdigest(),
                  bytes=len(target),max_bytes=max_bytes,fuel=fuel,tape=tape)
    if strict:
        contract.update(strict=strict_audit())
    if unicorn:
        import general_unicorn
        contract.update(unicorn=version('unicorn'),emulator=sha256(Path(general_unicorn.__file__).read_bytes()).hexdigest())
    state=dict(contract=contract,layers=[],witness=None)
    path=Path(checkpoint) if checkpoint is not None else None
    if path and path.exists():
        saved=json.loads(path.read_text())
        state=saved['state']
        if saved['digest']!=_digest(state) or state['contract']!=contract:
            raise ValueError('checkpoint changed or incompatible profile, target, fuel or bound')
    layers=state['layers']
    budget=trials
    if state['witness'] is None:
        for n in range(max(0,len(layers)-1),max_bytes+1):
            count=ways(n,need)
            if len(layers)<=n:
                layers.append(dict(length=n,total=256**n,excluded=256**n-count,
                                   tested=0,reasons={},first_open=None))
            row=layers[n]
            reasons=Counter(row['reasons'])
            while budget and row['tested']<count:
                index=row['tested']
                code=unrank(n,need,index)
                verdict,why=evaluate(code,target,fuel,unicorn=unicorn,tape=tape,strict=strict)
                reasons[why]+=1
                row['tested']+=1
                budget-=1
                if verdict=='open' and row['first_open'] is None:row['first_open']=index
                if verdict=='yes':
                    state['witness']=code.hex()
                    break
            row['reasons']=dict(reasons)
            if state['witness'] is not None or row['tested']<count:break
    winner=state['witness']
    upper=len(bytes.fromhex(winner)) if winner is not None else None
    lower=max_bytes+1
    open_count=0
    for n,row in enumerate(layers):
        count=ways(n,need)
        reasons=row['reasons']
        unknown=reasons.get('unmodeled',0)+reasons.get('unknown-decode',0)
        if (row['length']!=n or row['excluded']!=256**n-count or row['total']!=256**n
            or not 0<=row['tested']<=count or sum(reasons.values())!=row['tested']
            or bool(unknown)!=(row['first_open'] is not None)
            or (n+1<len(layers) and row['tested']!=count)):
            raise ValueError('bad layer')
        open_count+=unknown
        if unknown or row['tested']<count or n==upper:lower=min(n,lower)
    if upper is not None:
        if (upper!=len(layers)-1 or evaluate(bytes.fromhex(winner),target,fuel,unicorn=unicorn,tape=tape,strict=strict)[0]!='yes'
            or unrank(upper,need,layers[-1]['tested']-1).hex()!=winner):
            raise ValueError('witness replay failed')
    elif len(layers)<=max_bytes:lower=min(lower,len(layers))
    if path:
        tmp=path.with_name(path.name+'.tmp')
        tmp.write_text(json.dumps(dict(digest=_digest(state),state=state)))
        tmp.replace(path)
    return dict(**state,lower=lower,upper=upper,optimal=upper is not None and lower==upper,
                excluded_through_bound=lower>max_bytes,unresolved_evaluated=open_count,
                evaluated=sum(row['tested'] for row in layers))


def demo(unicorn=False):
    start=time.monotonic(),time.process_time()
    kwargs=dict(fuel=8,trials=10000)
    out=dict(zero=solve(b'\0',max_bytes=2,**kwargs),
             dword=solve(bytes(4),max_bytes=2,**kwargs),
             tape=solve(b'\1',max_bytes=3,tape=True,**kwargs),
             raw=solve(b'\1',max_bytes=2,**kwargs))
    if unicorn:
        out['qword']=solve(bytes(8),max_bytes=3,tape=True,unicorn=True,**kwargs)
    out['timing']=dict(wall_s=time.monotonic()-start[0],cpu_s=time.process_time()-start[1])
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('target',help='target output in hexadecimal')
    p.add_argument('--max-bytes',type=int,required=True)
    p.add_argument('--fuel',type=int,required=True)
    p.add_argument('--trials',type=int,default=10000)
    p.add_argument('--strict',action='store_true')
    p.add_argument('--unicorn',action='store_true')
    p.add_argument('--tape',action='store_true')
    p.add_argument('--checkpoint',type=Path)
    args=vars(p.parse_args())
    args['target']=bytes.fromhex(args['target'])
    print(json.dumps(solve(**args),indent=2))
