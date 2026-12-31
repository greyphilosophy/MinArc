"""Optional Unicorn 2.1.4 backend for the raw body search.

Every emulated step is decoded first. No syscalls, ports, privileged,
timing or randomness instructions. All guest pages are private, static,
non-overlapping and non-host-backed. Unmodeled instructions, ambiguity
or emulator faults leave a region open. No candidate is run natively.
"""
from iced_x86 import Decoder, Mnemonic, OpKind, RegisterExt
import unicorn as uc
from unicorn import x86_const as reg

BASE,OUT,STACK=0x1000000,0x2000000,0x3000000
STACK_SIZE=65536
ALLOWED={getattr(Mnemonic,name) for name in """
MOV MOVZX MOVSX MOVSXD XCHG LEA BSWAP CBW CWDE CDQE CWD CDQ CQO
ADD SUB XOR OR AND INC DEC NEG NOT ADC SBB CMP TEST IMUL MUL
JMP JE JNE JB JAE JA JBE JG JGE JL JLE JS JNS JNO JO JP JNP
LOOP JRCXZ CLC STC CMC CLD STD NOP PUSH POP
""".split()}
STORES={Mnemonic.STOSB,Mnemonic.STOSW,Mnemonic.STOSD,Mnemonic.STOSQ,
        Mnemonic.MOVSB,Mnemonic.MOVSW,Mnemonic.MOVSD,Mnemonic.MOVSQ}


def safe(i):
    if i.is_invalid or i.has_lock_prefix or i.has_rep_prefix or i.has_repne_prefix:
        return False
    if i.mnemonic in STORES:
        return i.is_string_instruction
    if i.mnemonic not in ALLOWED:return False
    return all(i.op_kind(j)!=OpKind.REGISTER or RegisterExt.is_gpr(i.op_register(j))
               for j in range(i.op_count))


def emulate(code,target,fuel,tape=False):
    unknown=('open','unmodeled')
    if uc.__version__!='2.1.4':raise ValueError('requires Unicorn 2.1.4')
    if not code or not fuel:return 'no','fuel'
    if max(len(code),len(target))>=0x1000000:return unknown
    if not safe(Decoder(64,code[:15]).decode()) and code[0]!=0xc3:return unknown
    mu=uc.Uc(uc.UC_ARCH_X86,uc.UC_MODE_64)
    page=lambda n:max(4096,(n+4095)&~4095)
    mu.mem_map(BASE,page(len(code)),uc.UC_PROT_READ|uc.UC_PROT_EXEC)
    mu.mem_write(BASE,code)
    mu.mem_map(OUT,page(len(target)),uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    mu.mem_map(STACK,STACK_SIZE,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
    for r,v in [(reg.UC_X86_REG_RIP,BASE),(reg.UC_X86_REG_RDI,OUT),
                (reg.UC_X86_REG_RSI,BASE+3),(reg.UC_X86_REG_RCX,len(target)),
                (reg.UC_X86_REG_RSP,STACK+STACK_SIZE),(reg.UC_X86_REG_EFLAGS,2)]:
        mu.reg_write(r,v)
    out=0
    failed=None
    is_store=False
    expected=0
    seen=0

    def dispatch(m,address,size,_):
        nonlocal seen,failed
        if address!=expected or size!=ins.len:
            failed=unknown
            m.emu_stop()
        seen+=1

    def memory(m,access,address,size,value,_):
        nonlocal out,failed
        if STACK<=address and address+size<=STACK+STACK_SIZE:return
        if access==uc.UC_MEM_READ:
            if BASE<=address and address+size<=BASE+len(code):return
            if OUT<=address and address+size<=OUT+out:return
            failed=unknown
        elif OUT<=address<OUT+page(len(target)):
            if address!=OUT+out or out+size>len(target) or (tape and not is_store):
                failed=('no','output-order')
            elif size>8:
                failed=unknown
            elif value & ((1<<(8*size))-1)!=int.from_bytes(target[out:out+size],'little'):
                failed=('no','prefix')
            else:
                out+=size
                return
        else:
            failed=unknown
        m.emu_stop()

    mu.hook_add(uc.UC_HOOK_CODE,dispatch)
    mu.hook_add(uc.UC_HOOK_MEM_READ|uc.UC_HOOK_MEM_WRITE,memory)
    undef=0
    for step in range(fuel):
        expected=mu.reg_read(reg.UC_X86_REG_RIP)
        pc=expected-BASE
        if not 0<=pc<len(code):return 'no','fetch'
        if code[pc]==0xc3:
            if out!=len(target):return 'no','length'
            if out and bytes(mu.mem_read(OUT,out))!=target:return unknown
            return 'yes','emulated-return'
        ins=Decoder(64,code[pc:pc+15],ip=expected).decode()
        if not safe(ins) or ins.rflags_read&undef:return unknown
        is_store=ins.mnemonic in STORES
        undef=(undef&~ins.rflags_modified)|ins.rflags_undefined
        try:mu.emu_start(expected,0,count=1)
        except uc.UcError:return unknown
        if failed:return failed
        if seen!=step+1:return unknown
    return 'no','fuel'
