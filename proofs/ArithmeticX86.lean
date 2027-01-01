import proofs.ArithmeticSafety

/-! Projected SysV x86-64 arithmetic blocks. Only live register results are
observed. See research/shortest_x86/arithmetic for the object and assumptions. -/
namespace MinArc.ArithmeticCoder.X86
open Machine

structure Regs where
  ax : Nat
  cx : Nat
  dx : Nat
  di : Nat
  si : Nat

abbrev W64 := 18446744073709551616

/-- Straight-line decoder for the shared block, from the two zero-extended
    loads up to the condition-code producer. Reject every unknown encoding. -/
def exec : List Nat → Regs → Option Regs
  | [], r => some r
  | 0x48::0x89::0xf8::bs, r => exec bs {r with ax := r.di}
  | 0x48::0x89::0xca::bs, r => exec bs {r with dx := r.cx}
  | 0x48::0x83::0xc1::1::bs, r => exec bs {r with cx := (r.cx+1)%W64}
  | 0x48::0x29::0xf9::bs, r => exec bs {r with cx := (r.cx+W64-r.di)%W64}
  | 0xbf::a::b::c::d::bs, r => exec bs {r with di := a+b*256+c*65536+d*16777216}
  | 0x29::0xf7::bs, r => exec bs {r with di := (r.di+W32-r.si)%W32}
  | 0x48::0x0f::0xaf::0xcf::bs, r => exec bs {r with cx := (r.cx*r.di)%W64}
  | 0x48::0xc1::0xe9::n::bs, r => exec bs {r with cx := r.cx / 2^(n%64)}
  | 0x01::0xc1::bs, r => exec bs {r with cx := (r.cx+r.ax)%W32}
  | _, _ => none

def common : List Nat :=
  [0x48,0x89,0xf8,0x48,0x89,0xca,0x48,0x83,0xc1,1,0x48,0x29,0xf9,
   0xbf,0,0,0,0x40,0x29,0xf7,0x48,0x0f,0xaf,0xcf,0x48,0xc1,0xe9,0x1e,1,0xc1]

def rcx (l h p : Nat) :=
  (((((h+1)%W64+W64-l)%W64 * ((QUARTER+W32-p)%W32))%W64)/QUARTER+l)%W32

theorem decode_common (a d l h p : Nat) :
    exec common ⟨a,h,d,l,p⟩ =
      some ⟨l,rcx l h p,h,(QUARTER+W32-p)%W32,p⟩ := by
  rfl

theorem rcx_ok {l h p : Nat} (i : Inv l h) (a : 1 ≤ p) (b : p < QUARTER) :
    rcx l h p = mid l h p := by
  have m := (mid_interior i a b).2
  have t := mid_mul_no_u64_overflow (lo := l) i.2.2.1 b
  have le := i.1
  have hh := i.2.1
  have w := i.2.2.1
  have s : ((h+1)%W64+W64-l)%W64 = h-l+1 := by unfold W64; omega
  have q : (QUARTER+W32-p)%W32 = QUARTER-p := by unfold W32 QUARTER at *; omega
  unfold rcx
  rw [s,q,Nat.mod_eq_of_lt t,Nat.add_comm]
  exact Nat.mod_eq_of_lt (Nat.lt_of_le_of_lt m w)

theorem execute_mid {l h p : Nat} (i : Inv l h) (a : 1 ≤ p) (b : p < QUARTER)
    (ax dx : Nat) :
    exec common ⟨ax,h,dx,l,p⟩ =
      some ⟨l,mid l h p,h,(QUARTER+W32-p)%W32,p⟩ := by
  rw [decode_common,rcx_ok i a b]

/-- TEST ESI,0xbfffffff followed by JE. -/
theorem bypass {p : Nat} (h : p ≤ QUARTER) :
    (p &&& 0xbfffffff) = 0 ↔ p = 0 ∨ p = QUARTER := by
  unfold QUARTER at *
  by_cases e : p = 1073741824
  · subst p; decide
  have t : (p &&& 0xbfffffff) = p := by
    apply Nat.eq_of_testBit_eq
    intro j
    rw [Nat.testBit_and, show 0xbfffffff = (2^31 ||| (2^30-1)) by decide,
      Nat.testBit_or,Nat.testBit_two_pow,Nat.testBit_two_pow_sub_one]
    by_cases u : j < 30
    · simp [u]
    · have w : p < 2^j := Nat.lt_of_lt_of_le (show p < 2^30 by omega)
        (Nat.pow_le_pow_right (by decide) (by omega))
      simp [Nat.testBit_lt_two_pow w]
  simp [t,e]

def masked (l h : Nat) :=
  ((l ||| (h <<< 32)) &&& 0x4000000040000000) = 0x40000000

theorem mask_ok {l h : Nat} (w : l < W32) :
    masked l h ↔ l.testBit 30 = true ∧ h.testBit 30 = false := by
  unfold masked
  rw [show 0x4000000040000000 = (2^30 ||| 2^62) by decide,
    show 0x40000000 = 2^30 by decide]
  have z : l.testBit 62 = false := Nat.testBit_lt_two_pow (by unfold W32 at w; omega)
  constructor
  · intro eq
    have a := congrArg (fun x : Nat => x.testBit 30) eq
    have b := congrArg (fun x : Nat => x.testBit 62) eq
    simp only [Nat.testBit_and,Nat.testBit_or,Nat.testBit_shiftLeft,Nat.testBit_two_pow] at a b
    simp [z] at a b
    exact ⟨a,b⟩
  · rintro ⟨a,b⟩
    apply Nat.eq_of_testBit_eq
    intro j
    by_cases t : 30 = j
    · subst j; simp only [Nat.testBit_and,Nat.testBit_or,Nat.testBit_shiftLeft,Nat.testBit_two_pow] <;> simp [a]
    by_cases u : 62 = j
    · subst j; simp only [Nat.testBit_and,Nat.testBit_or,Nat.testBit_shiftLeft,Nat.testBit_two_pow] <;> simp [z,b]
    simp only [Nat.testBit_and,Nat.testBit_or,Nat.testBit_two_pow]; simp [t,u]


def jsBranch (l h : Nat) : RenormKind :=
  if (l ^^^ h).testBit 31 then
    if ((l ||| (h <<< 32)) &&& 0x4000000040000000) = 0x40000000 then .e3 else .stop
  else if l / HALF = 0 then .e1 else .e2

theorem js_ok {l h : Nat} (le : l ≤ h) (w : h < W32) : jsBranch l h = branch l h := by
  have wl := Nat.lt_of_le_of_lt le w
  have sf : (l ^^^ h).testBit 31 = true ↔ ¬ l / HALF = h / HALF := by
    rw [Nat.testBit_xor, Nat.testBit_to_div_mod, Nat.testBit_to_div_mod]
    unfold HALF W32 at *
    simp; omega
  have m : masked l h ↔ l / QUARTER % 2 = 1 ∧ h / QUARTER % 2 = 0 := by
    rw [mask_ok wl,Nat.testBit_to_div_mod,Nat.testBit_to_div_mod]
    unfold QUARTER
    simp; omega
  unfold jsBranch branch
  unfold masked at m
  simp only [sf,m,ite_not]

/-- LEA EDX,[RCX-1] or MOV [lo],ECX after the unsigned compare. -/
def storeCut (l h m : Nat) (bit : Bool) :=
  if bit then (m,h) else (l,(m+W32-1)%W32)

private theorem pred_ok (m : Nat) (v : 0 < m) (w : m < W32) :
    (m+W32-1)%W32 = m-1 := by unfold W32 at *; omega

theorem store_ok {l h p : Nat} (i : Inv l h) (a : 1 ≤ p) (b : p < QUARTER) (bit : Bool) :
    storeCut l h (rcx l h p) bit = narrow l h p bit := by
  rw [rcx_ok i a b]
  have v := mid_interior i a b
  have w := i.2.2.1
  have e := pred_ok (mid l h p) (Nat.lt_of_le_of_lt (Nat.zero_le _) v.1) (Nat.lt_of_le_of_lt v.2 w)
  unfold storeCut narrow
  rw [e]

theorem padding_cmp (rest : Nat) (w : rest < W64) :
    (rest+W64-2)%W64 ≤ 7 ↔ 2 ≤ rest ∧ rest ≤ 9 := by
  unfold W64 at *
  omega

end MinArc.ArithmeticCoder.X86
