import Dequant

/- Arithmetic identities over natural numbers. The intermediate bounds
   justify the unsigned 32-bit split used in the reader. -/
namespace MinArc.Dequant.Arithmetic

def splitProduct (span w d : Nat) := span / d * w + span % d * w / d

theorem sameCut (span w d : Nat) (hd : 0 < d) :
    splitProduct span w d = span*w/d := by
  have a : span*w = d*(span/d*w) + span%d*w := by
    rw [← Nat.mul_assoc, ← Nat.add_mul,Nat.add_comm (d*(span/d)),Nat.mod_add_div]
  unfold splitProduct
  rw [a,Nat.mul_add_div hd]

theorem inside {lo hi w d : Nat} (ss : lo < hi) (hw : w < d) :
    lo ≤ lo + splitProduct (hi-lo) w d ∧ lo + splitProduct (hi-lo) w d < hi := by
  have hd : d > 0 := by omega
  rw [sameCut _ _ _ hd]
  have a : (hi-lo)*w / d < hi-lo :=
    (Nat.div_lt_iff_lt_mul hd).mpr (Nat.mul_lt_mul_of_pos_left hw (by omega))
  exact ⟨Nat.le_add_right _ _, by omega⟩

theorem safeWord {lo hi w d : Nat} (ss : lo < hi) (h : hi < 4294967296)
    (hw : w < d) (den : d ≤ 65536) :
    (hi-lo)%d*w < 4294967296 ∧ (hi-lo)/d*w < 4294967296 ∧
    lo + (hi-lo)/d*w < 4294967296 ∧ lo + splitProduct (hi-lo) w d < 4294967296 := by
  have hr := Nat.mod_lt (hi-lo) (show d > 0 by omega)
  have hmul := Nat.mul_le_mul (show (hi-lo)%d ≤ 65535 by omega)
                               (show w ≤ 65535 by omega)
  have a := (inside ss hw).2
  unfold splitProduct at *
  have hn := Nat.zero_le ((hi-lo)%d*w/d)
  omega

theorem weightedCut {lo hi p scale : Nat} (ss : lo < hi) (hp : p < scale)
    (hs : scale ≤ 32768) (h : hi < 4294967296) :
    let w := 2*p+1
    let d := 2*scale
    let m := lo + splitProduct (hi-lo) w d
    m = lo + (hi-lo)*w/d ∧ lo ≤ m ∧ m < hi ∧ (hi-lo)%d*w < 4294967296 := by
  dsimp only
  have hw : 2*p+1 < 2*scale := by omega
  exact ⟨congrArg (lo + ·) (sameCut _ _ _ (by omega)),(inside ss hw).1,
    (inside ss hw).2,(safeWord ss h hw (by omega)).1⟩

-- Direct 64-bit multiply, valid even for the largest 15-bit probability.
theorem safeWide {span w : Nat} (hs : span < 4294967296) (hw : w < 65536) :
    span*w < 18446744073709551616 := by
  have a := Nat.mul_le_mul (show span ≤ 4294967295 by omega)
                           (show w ≤ 65535 by omega)
  omega

-- Masked past byte and five low bits. Only the selected rows need nonzero weights.
theorem historyBound (x last : Nat) (hx : x < 256) (hl : last < 32) :
    15872 ≤ 15872+x*32+last ∧ 15872+x*32+last < 24064 := by omega

structure Entry where
  id : Nat
  main : Nat
  packed : Nat
deriving DecidableEq

def bytes (r : Entry) :=
  232 + 704 + 50 + 100 + r.packed + 37781 + r.main + 5702 + 18275

def audit (rows : List Entry) (w : Entry) (n : Nat) :=
  decide (rows.map Entry.id = List.range n) && decide (w ∈ rows) &&
  rows.all (fun r => decide (bytes w ≤ bytes r))

theorem complete {rows : List Entry} {w : Entry} {n : Nat} (ok : audit rows w n = true) :
    w ∈ rows ∧ (∀ r ∈ rows, bytes w ≤ bytes r) ∧
    ∀ id < n, ∃ r ∈ rows, r.id = id := by
  simp only [audit,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true] at ok
  refine ⟨ok.1.2,ok.2,?_⟩
  intro i hi
  have a : i ∈ rows.map Entry.id := by rw [ok.1.1]; exact List.mem_range.mpr hi
  exact List.mem_map.mp a

theorem executableMinimum {rows : List Entry} {w : Entry} {n : Nat}
    (ok : audit rows w n = true) (size : Nat → Nat) (recovers : Nat → Prop)
    (measured : ∀ r ∈ rows, size r.id = bytes r) (tested : recovers w.id) :
    recovers w.id ∧ size w.id = bytes w ∧ ∀ i < n, size w.id ≤ size i := by
  obtain ⟨hw,best,covers⟩ := complete ok
  refine ⟨tested,measured w hw,?_⟩
  intro i hi
  obtain ⟨r,hr,rfl⟩ := covers i hi
  rw [measured w hw,measured r hr]
  exact best r hr

#print axioms weightedCut
#print axioms safeWord
#print axioms safeWide
#print axioms historyBound
#print axioms executableMinimum
end MinArc.Dequant.Arithmetic
