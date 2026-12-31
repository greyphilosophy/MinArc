"""Local SMT checks for two linked Calgary loader templates. No code execution.

The pinned code skeleton fixes branch targets, opcodes, register allocation,
mask decoding, and the floating-point schedule. Variable address and length
fields are read from the linked instructions, then checked against the ELF.
These lemmas use ordinary mapped RAM and a private stack. No syscall, SSE
arithmetic, inner decompressor or arbitrary instruction semantics are proved.
"""
import ctypes as c
import hashlib
import json
import struct
import sys
import time
from pathlib import Path

from iced_x86 import Decoder, FlowControl

# Hash after clearing only the indicated four-byte linked operand fields.
# entry: (number of instructions, number of instruction bytes, fields, sha)
CONTROL=(214,723,(1,2,15,19,26,34,43,59,160,162,164,175,179,187,188,191,195),
         'df61023ae7100b608de64f992ac2d8d41691bc90eca9a5d4b97ad199a1ef60fa')
WINNER=(217,707,(1,2,16,36,45,61,162,164,178,182,191,194,198),
        '884f1ccb27d545b90568403368a2cc1048ec310cf89dd60bd1e6c202cb9f7569')


def _require(ok,what):
    if not ok:raise ValueError(what)


def _digest(x):
    return hashlib.sha256(x).hexdigest()


class Solver:
    """Use the local Z3 C interface directly. Never treat unknown as proof."""
    def __init__(self):
        self.lib=c.CDLL('libz3.so.4')
        p=c.c_void_p
        def api(name,result,*args):
            fn=getattr(self.lib,'Z3_'+name)
            fn.argtypes=args
            fn.restype=result
            return fn
        self.version=api('get_full_version',c.c_char_p)().decode()
        cfg=api('mk_config',p)()
        self.ctx=api('mk_context',p,p)(cfg)
        api('del_config',None,p)(cfg)
        self.delete=api('del_context',None,p)
        self.smt=api('eval_smtlib2_string',c.c_char_p,p,c.c_char_p)
        # A parser error should raise here, never terminate the caller.
        self.handler=c.CFUNCTYPE(None,p,c.c_uint)(lambda ctx,num:None)
        api('set_error_handler',None,p,p)(self.ctx,self.handler)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.delete(self.ctx)

    def check(self,formula):
        text='(reset) (set-option :timeout 5000) (set-logic QF_AUFBV) '+formula+' (check-sat)'
        reply=self.smt(self.ctx,text.encode()).decode().strip()
        if reply=='sat':
            return reply,self.smt(self.ctx,b'(get-model)').decode().strip()
        if reply!='unsat':raise RuntimeError('Z3 could not prove obligation: '+reply)
        return reply,None


def _decode(blob):
    _require(len(blob)>1110 and blob[:7]==b'\x7fELF\x02\x01\x01','ELF64 LE')
    et,em,_,entry,ph=struct.unpack_from('<HHIQQ',blob,16)
    _require((et,em,entry,ph)==(2,62,0x4000e8,64) and
             struct.unpack_from('<HH',blob,54)==(56,3),'loader profile')
    base=0x400000
    tx=struct.unpack_from('<IIQQQQQQ',blob,64)
    ram=struct.unpack_from('<IIQQQQQQ',blob,120)
    _require(tx[:4]==(1,5,0,base) and tx[5:7]==(len(blob),len(blob))
             and ram[:2]==(1,6) and ram[5]==0,'segment profile')
    start=entry-base
    template=next((x for x in (WINNER,CONTROL) if blob[start+x[1]:start+x[1]+2]==b'm\0'),None)
    _require(template is not None,'unknown template')
    count,width,fields,pinned=template
    code=bytearray(blob[start:start+width])
    reader=Decoder(64,code,ip=entry)
    instructions=[]
    params={}
    for i,ins in enumerate(reader):
        _require(not ins.is_invalid,'invalid opcode')
        instructions.append(ins)
        if i not in fields:continue
        off=reader.get_constant_offsets(ins)
        _require(off.immediate_size+off.displacement_size==4,'unexpected variable field')
        p=ins.ip-entry+off.immediate_offset+off.displacement_offset
        params[i]=int.from_bytes(code[p:p+4],'little')
        code[p:p+4]=bytes(4)
    _require(len(instructions)==count and _digest(code)==pinned,'unsupported instruction skeleton')
    targets={ins.ip for ins in instructions}
    branches=[x for x in instructions if x.flow_control in
              (FlowControl.CONDITIONAL_BRANCH,FlowControl.UNCONDITIONAL_BRANCH) or x.is_call_near]
    _require(all(x.near_branch_target in targets for x in branches),'invalid branch target')
    name=entry+width
    digits=name+50
    packet=digits+105
    masks=blob[digits-base:packet-base]
    _require(masks.count(66)==32 and masks[-1]==66,'invalid mask stream')
    counts=ram[3]
    weights=counts+33554432
    mask=weights+819200+128+16+128
    out=mask+256
    win=template==WINNER
    n=params[191 if win else 188]
    filt=params[182 if win else 179]-out+4
    packed=params[164 if win else 162]-packet
    tail=params[194 if win else 191]
    _require(ram[3]>=base+len(blob) and ram[3]%16==0 and out+n<2**32
             and ram[3]+ram[6]==out+n,'BSS extent')
    _require(n==filt+4800 and filt>=5 and packed>=4 and tail>0
             and packet+packed+tail==base+len(blob),'stream extents')
    expected=([digits,mask,weights,weights,weights,counts,out+n,packet+packed,
               out-5,out+filt-4,n,tail,name] if win else
              [digits,mask,weights,packet+4,out,weights,weights,counts,out+n,
               packet+packed,out,out-5,out+filt-4,out,n,tail,name])
    _require(list(params.values())==expected,'linked operand mismatch')
    return dict(instructions=count,branches=len(branches),skeleton=pinned,code=width,
                length=n,filter_size=filt,packed=packed,tail=tail,packet=packet,
                mask=mask,out=out,counts=counts),instructions


def _bv(n,width=32):
    return f'(_ bv{n%(1<<width)} {width})'


def _declare(*names,width=32):
    return ' '.join(f'(declare-const {name} (_ BitVec {width}))' for name in names)


def _goals(info,ins):
    """Each formula is the negation of a required local postcondition."""
    win=info['instructions']==217
    # Concrete iteration count and step are decoded from the two operands.
    stride=ins[11].immediate(1)
    rounds=ins[3].immediate(0)
    yield 'mask-output-address',f'''(assert (distinct
      (bvadd {_bv(info['mask'])} (bvmul {_bv(rounds)} {_bv(stride)}))
      {_bv(info['out'])}))'''
    if win:
        # All 32-bit packet addresses, including wrapped low-word arithmetic.
        sub=ins[14].immediate(1)
        disp=ins[20].memory_displacement
        yield 'packet-pointer',_declare('endp')+f''' (assert (distinct
            (bvadd (bvsub endp {_bv(sub)}) {_bv(disp)}) (bvadd endp #x00000004)))'''
        # Model spill and nested stack slots as 64-bit words indexed by RSP.
        yield 'private-stack-carry',_declare('sp','p','t',width=64)+'''
           (declare-const ram (Array (_ BitVec 64) (_ BitVec 64)))
           (define-fun addr () (_ BitVec 64) (bvsub sp (_ bv8 64)))
           (define-fun pushed () (Array (_ BitVec 64) (_ BitVec 64)) (store ram addr p))
           (define-fun nested () (Array (_ BitVec 64) (_ BitVec 64))
             (store pushed (bvsub addr (_ bv8 64)) t))
           (assert (or (distinct (select nested addr) p)
                       (distinct (bvadd addr (_ bv8 64)) sp)))'''
        yield 'write-exit-zero',_declare('requested','written','r10',width=64)+'''
           (assert (= (bvsub requested written) (_ bv0 64)))
           (assert (distinct (bvsub requested written) (bvxor r10 r10)))'''
        # RBP and R12 exchange roles through a permutation. Check the
        # arithmetic and decision-dependent address using both assignments.
        yield 'renamed-low-register',_declare('rbp','r12','value','high','base','prefix')+'''
           (declare-const bit (_ BitVec 1))
           (define-fun lo () (_ BitVec 32) r12)
           (define-fun newbp () (_ BitVec 32) lo)
           (define-fun oldbit () (_ BitVec 32) ((_ zero_extend 31) bit))
           (define-fun new12 () (_ BitVec 32) (concat (_ bv0 24) ((_ zero_extend 7) bit)))
           (assert (or (distinct (bvsub high lo) (bvsub high newbp))
             (distinct (bvadd value lo) (bvadd value newbp))
             (distinct (bvadd (bvmul prefix #x00000002) oldbit)
                       (bvadd (bvmul prefix #x00000002) new12))
             (distinct (bvadd base (bvmul oldbit #x00000004))
                       (bvadd base (bvmul new12 #x00000004)))))'''
    # For all hash states, the top-22-bit index and either counter lane
    # stay in the 32 MiB table. No assumptions on the hash distribution.
    shift=ins[60 if win else 58].immediate(1)
    yield 'counter-table-extent',_declare('h',width=64)+f'''
        (define-fun slot () (_ BitVec 64) (bvlshr h {_bv(shift,64)}))
        (assert (bvuge (bvadd (bvmul slot (_ bv8 64)) (_ bv7 64)) (_ bv33554432 64)))'''
    # The sign bit of CL after each ADD exits exactly at 128.
    for site in ([83,125,141] if win else [81,123,139]):
        step=ins[site].immediate(1)
        yield f'jns-{site}',_declare('cl',width=8)+f'''
           (assert (bvult cl #x80))
           (assert (distinct (bvsge (bvadd cl {_bv(step,8)}) #x00)
                      (bvult (bvadd ((_ zero_extend 1) cl) {_bv(step,9)}) (_ bv128 9))))'''
    for site in ([85,127] if win else [83,125]):
        step=ins[site].immediate(1)
        yield f'jno-{site}',_declare('dl',width=8)+f'''
           (assert (and (bvuge dl #x70) (bvult dl #x80)))
           (define-fun plus () (_ BitVec 9) (bvadd ((_ sign_extend 1) dl) {_bv(step,9)}))
           (assert (distinct (= ((_ extract 8 8) plus) ((_ extract 7 7) plus))
                             (bvult dl #x7c)))'''
    # SETBE, two CMOVs and LEA implement the inclusive partition. The
    # cut must be strictly below upper. No claim about float prediction.
    yield 'inclusive-interval-branch',_declare('l','h','x','mid')+'''
        (assert (and (bvule l x) (bvule x h) (bvule l mid) (bvult mid h)))
        (define-fun nl () (_ BitVec 32) (ite (bvugt x mid) (bvadd mid #x00000001) l))
        (define-fun nh () (_ BitVec 32) (ite (bvule x mid) mid h))
        (assert (not (and (bvule l nl) (bvule nl x) (bvule x nh) (bvule nh h))))'''


def audit(blob:bytes):
    start=time.process_time()
    info,ins=_decode(blob)
    with Solver() as solver:
        goals={}
        for label,query in _goals(info,ins):
            state,model=solver.check(query)
            if state!='unsat':raise ValueError(f'{label}: counterexample {model}')
            goals[label]=state
        return dict(backend='libz3',version=solver.version,image=_digest(blob),
                    profile=info,obligations=goals,proved=len(goals),
                    complete_isa=False,cpu_s=round(time.process_time()-start,6))


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes()),indent=2))
