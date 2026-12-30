import subprocess
import tempfile
import unittest
from pathlib import Path

from z3_semantics import Solver, audit
from equivalence import HERE, r, choices, realize, rename, layouts


def assembly(w,src):
    (w/'test.S').write_text(src)
    subprocess.run(['gcc','-static','-nostdlib','-no-pie','-Wl,--build-id=none,-T,loader.ld',
                    '-DLENGTH=29576','-DFILTER_SIZE=24776','-DPACKED=12973',
                    'test.S','-o','test'],cwd=w,check=True)
    syms={parts[2]:int(parts[0],16) for line in subprocess.check_output(
        ['nm','test'],cwd=w,text=True).splitlines() if len(parts:=line.split())==3}
    r.s.backend().strip_sections(w/'test')
    return (w/'test').read_bytes(),syms


class SemanticAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Synthetic data checks the parameterized layout. Neither file runs.
        with tempfile.TemporaryDirectory() as folder:
            w=Path(folder)
            (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
            (w/'digits').write_bytes(b'\x01\x01B'*23 + b'\x01\x01\x01B'*9)
            (w/'payload').write_bytes(bytes(12973+558913))
            src=(HERE/'unified.S').read_text().replace('558948','558913')
            cls.control,syms=assembly(w,src)
            program=realize(src,choices(src,syms),[1]*5)
            cls.winner,_=assembly(w,rename(program,list(layouts())[5]))

    def test_templates(self):
        for image,count in [(self.control,8),(self.winner,12)]:
            report=audit(image)
            self.assertFalse(report['complete_isa'])
            self.assertEqual(report['proved'],count)
            self.assertEqual(report['profile']['packed'],12973)
            self.assertEqual(report['profile']['filter_size'],24776)
            self.assertEqual(set(report['obligations'].values()),{'unsat'})

    def test_unknown_code_and_faulty_relocation(self):
        for offset in [232,234,232+645]:
            mutated=bytearray(self.winner)
            mutated[offset]^=1
            with self.assertRaises(ValueError):
                audit(bytes(mutated))

    def test_counterexample(self):
        # A store to the same stack slot is a counterexample to a carry
        # claim that lacks the disjointness condition.
        with Solver() as solver:
            status,model=solver.check("""
              (declare-const a (_ BitVec 64))
              (declare-const b (_ BitVec 64))
              (declare-const m (Array (_ BitVec 64) (_ BitVec 64)))
              (assert (distinct a (select (store (store m #x0000000000000000 a)
                        #x0000000000000000 b) #x0000000000000000)))""")
            self.assertEqual(status,'sat')
            self.assertIn('define-fun',model)
            with self.assertRaises(RuntimeError):
                solver.check('(assert malformed)')


if __name__=='__main__':unittest.main()
