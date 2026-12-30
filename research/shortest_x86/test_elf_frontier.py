import unittest
from elf_frontier import classify,demo,overlap,projected


class Structural(unittest.TestCase):
    def test_exact_floor(self):
        word=overlap()
        self.assertTrue(all(classify(word[:i])!='unresolved' for i in range(68)))
        self.assertEqual(classify(word),'unresolved')
        self.assertEqual(classify(word+bytes(4096)),'unresolved')

    def test_overlay_changes(self):
        for i in [0,4,12,16,20,28,32,44,54,56]:
            word=bytearray(overlap())
            word[i]=0
            self.assertNotEqual(classify(word),'unresolved')

    def test_count(self):
        for n in [68,111,112,65535,65536,572971]:
            self.assertEqual(projected(n),2*sum(max(0,n-56*k+1) for k in range(1,1171)))
        self.assertEqual(projected(572971),1264030560)
        row=demo(overlap()+bytes(572972-68))
        self.assertEqual(row['live_lengths'],[68,572971])
        self.assertLess(row['maximum_coefficient'],2**31)


    def test_all_short_offsets(self):
        # Any live file shorter than 68 bytes can be zero-extended to 67.
        # Exactly one program header must fit, with starting offset 0..11.
        from z3_semantics import Solver
        with Solver() as solver:
            for offset in range(12):
                self.assertEqual(solver.check(_relaxed(offset))[0],'unsat')


# Deliberately relax execute flags and segment memory bounds. Every
# eligible header must satisfy this smaller conjunction.
def _relaxed(p):
    def n(x,k=64):return f'(_ bv{x} {k})'
    def ext(x):return f'((_ zero_extend 1) {x})'
    def expr(i,k=8):
        term=f'b{i}'
        for j in range(1,k):term=f'(concat b{i+j} {term})'
        return term
    s=''.join(f'(declare-const b{i} (_ BitVec 8))\n' for i in range(67))
    def add(cond):
        nonlocal s
        s+=f'(assert {cond})\n'
    for i,x in enumerate([127,69,76,70,2,1]):add(f'(= b{i} {n(x,8)})')
    for i,k,z in [(18,2,62),(32,8,p),(54,2,56),(56,2,1),(p,4,1)]:add(f'(= {expr(i,k)} {n(z,k*8)})')
    off,va,sz,entry=map(expr,[p+8,p+16,p+32,24])
    add(f'(bvugt {sz} {n(0)})')
    add(f'(bvule (bvadd {ext(off)} {ext(sz)}) {n(67,65)})')
    add(f'(= ((_ extract 11 0) {off}) ((_ extract 11 0) {va}))')
    add(f'(bvule ((_ extract 63 12) {va}) ((_ extract 63 12) {entry}))')
    add(f'(bvule ((_ extract 64 12) {ext(entry)}) ((_ extract 64 12) (bvsub (bvadd {ext(va)} {ext(sz)}) {n(1,65)})))')
    return s
