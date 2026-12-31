"""Optional independent checks for emitted x86-64. Only generated fixtures run."""
import unittest
from importlib.util import find_spec

if __package__:
    from . import state_search as st
    from .test_proof_search import state_examples
else:
    import state_search as st
    from test_proof_search import state_examples


@unittest.skipUnless(find_spec("unicorn"),"optional Unicorn dependency")
class MachineTests(unittest.TestCase):
    def emulate(self, p, data):
        from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_RDI,UC_X86_REG_RCX,UC_X86_REG_RIP)
        base,dst = 0x10000,0x20000
        code = st.image(p)
        end = base+len(code)-len(p.table)-1
        self.assertEqual(code[end-base],195)
        model = st.verify(p,data,100000)
        self.assertIsNotNone(model)
        machine = Uc(UC_ARCH_X86,UC_MODE_64)
        machine.mem_map(base,4096)
        machine.mem_map(dst,4096)
        machine.mem_write(base,code)
        machine.reg_write(UC_X86_REG_RDI,dst)
        machine.reg_write(UC_X86_REG_RCX,len(data))
        trace = []
        machine.hook_add(UC_HOOK_CODE,lambda u,pc,size,user: trace.append(pc))
        machine.emu_start(base,end,count=100000)
        self.assertEqual(machine.reg_read(UC_X86_REG_RIP),end)
        self.assertEqual(machine.reg_read(UC_X86_REG_RDI),dst+len(data))
        self.assertEqual(machine.mem_read(dst,len(data)),data)
        self.assertEqual(len(trace)+1,model[2]+model[3])

    def test_discovered(self):
        for family,data in state_examples().items():
            with self.subTest(family=family):
                code,_ = st.discover(data)
                p = next(p for _,p in st.candidates(data) if st.image(p)==code)
                self.emulate(p,data)

    def test_boundaries(self):
        for a,b in ((0,255),(255,0),(128,128)):
            for cond,taken in (("eq",a==b),("ne",a!=b),("below",a<b),("aboveEq",a>=b)):
                p = st.Kernel((st.alu(176,a),),(("skip",cond,b,23),))
                self.emulate(p,bytes([a if taken else 23]))
        for d in (1,2,128,255):
            self.emulate(st.Kernel((("setD",d),),(("div",d-1),st.alu(4,1))),
                         bytes([((256*(d-1))//d+1)&255]))
            self.emulate(st.Kernel((("setD",d),),(("swap",),("xorAD",))),bytes([d]))
            self.emulate(st.Kernel((("setD",d),),(("lookup",),),bytes(range(256))),bytes([d]))
        self.emulate(st.Kernel((),(("inner",255,(st.alu(4,1),)),)),bytes([255,254]))
