"""Independently emulate a MinArc ELF prefix. No guest system calls reach the host."""
from pathlib import Path
import struct
from hashlib import sha256
from time import process_time,monotonic
import unicorn as u
from unicorn import x86_const as x


def unpack(blob,timeout=150):
    start=process_time(),monotonic()
    if (blob[:7]!=b'\x7fELF\x02\x01\x01' or len(blob)>1024*1024 or len(blob)<232 or
            struct.unpack_from('<HH',blob,16)!=(2,62) or
            struct.unpack_from('<HH',blob,54)!=(56,3)):
        raise ValueError('unsupported ELF')
    base=0x400000
    entry=struct.unpack_from('<Q',blob,24)[0]
    if entry!=base+232:raise ValueError('entry point')
    uc=u.Uc(u.UC_ARCH_X86,u.UC_MODE_64)
    for i in range(2):
        kind,perm,off,va,_,filesz,size,align=struct.unpack_from('<II6Q',blob,64+56*i)
        if (kind!=1 or perm!=[5,6][i] or va<base or va+size>0x10000000 or
            filesz>size or off+filesz>len(blob) or size>64*1024*1024):
            raise ValueError('invalid load segment')
        page=va&~4095
        uc.mem_map(page,((va+size+4095)&~4095)-page,u.UC_PROT_READ |
                   (u.UC_PROT_EXEC if i==0 else u.UC_PROT_WRITE))
        if filesz:uc.mem_write(va,blob[off:off+filesz])
    stack=0x70000000
    uc.mem_map(stack,65536,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(x.UC_X86_REG_RSP,stack+65520)
    uc.reg_write(x.UC_X86_REG_MXCSR,0x1f80)
    child=bytearray()
    events=[]
    def dispatch(vm,context):
        call,a,b,c,d,e=[vm.reg_read(reg) for reg in (
            x.UC_X86_REG_RAX,x.UC_X86_REG_RDI,x.UC_X86_REG_RSI,x.UC_X86_REG_RDX,
            x.UC_X86_REG_R10,x.UC_X86_REG_R8)]
        if call==319 and not events and vm.mem_read(a,2)==b'm\0' and b==1:
            vm.reg_write(x.UC_X86_REG_RAX,3)
        elif call==1 and events and a==3 and 0<c<=1048576-len(child):
            child.extend(vm.mem_read(b,c))
            vm.reg_write(x.UC_X86_REG_RAX,c)
        elif (call==322 and events==[319,1,1] and a==3 and vm.mem_read(b,1)==b'\0'
              and d==0 and e==4096 and vm.mem_read(c+8,8)==bytes(8)
              and vm.mem_read(int.from_bytes(vm.mem_read(c,8),'little'),2)==b'm\0'):
            vm.emu_stop()
        else:
            raise ValueError('unmodeled guest operation')
        events.append(call)
        vm.reg_write(x.UC_X86_REG_RCX,vm.reg_read(x.UC_X86_REG_RIP)+2)
        vm.reg_write(x.UC_X86_REG_R11,vm.reg_read(x.UC_X86_REG_EFLAGS))
    uc.hook_add(u.UC_HOOK_INSN,dispatch,None,1,0,x.UC_X86_INS_SYSCALL)
    uc.emu_start(entry,0,timeout=timeout*1000000)
    if events!=[319,1,1,322]:raise ValueError('incomplete emulation')
    return bytes(child),dict(version=u.__version__,calls=events,inner=sha256(child).hexdigest(),
        length=len(child),cpu_s=process_time()-start[0],wall_s=monotonic()-start[1])


if __name__=='__main__':
    import sys
    print(unpack(Path(sys.argv[1]).read_bytes())[1])
