import Std

namespace Fusion

-- A deterministic rule sees only the current decoder state. A conforming
-- trace may omit a symbol only if the rule predicts that exact symbol.
variable {S : Type} (infer : S → Option Bool) (step : S → Bool → S)

inductive Routes : S → List Bool → List Bool → Prop
  | stop (s) : Routes s [] []
  | known {s b bs wire} : infer s = some b →
      Routes (step s b) bs wire → Routes s (b :: bs) wire
  | send {s b bs wire} : infer s = none →
      Routes (step s b) bs wire → Routes s (b :: bs) (b :: wire)

def decode : Nat → S → List Bool → Option (List Bool × S)
  | 0, s, [] => some ([], s)
  | 0, _, _ => none
  | n+1, s, wire =>
    match infer s, wire with
    | some b, rest => (decode n (step s b) rest).map (fun p => (b :: p.1, p.2))
    | none, b :: rest => (decode n (step s b) rest).map (fun p => (b :: p.1, p.2))
    | none, [] => none

theorem exactState {s : S} {bits wire : List Bool}
    (h : Routes infer step s bits wire) :
    decode infer step bits.length s wire = some (bits, bits.foldl step s) := by
  induction h with
  | stop => rfl
  | known e _ ih => simp [decode, e, ih]
  | send e _ ih => simp [decode, e, ih]

-- A normalized E1/E2/E3 interval has no pending renormalization when
-- a reconstructed symbol bypasses the arithmetic partition.
def normal (l h : Nat) :=
  l < 2^31 ∧ 2^31 ≤ h ∧ (l < 2^30 ∨ 3*2^30 ≤ h)

theorem bypass (l h : Nat) (ok : normal l h) :
    ¬ (h < 2^31 ∨ 2^31 ≤ l ∨ (2^30 ≤ l ∧ h < 3*2^30)) := by
  unfold normal at ok
  omega

-- The map's copied byte comes from an earlier position, after the mode byte.
theorem header (pos offset : Nat) (lo : 256 ≤ offset)
    (start : 1+offset ≤ pos) (stop : pos < 1+offset+16) :
    pos-1-offset < 16 ∧ 1+(pos-1-offset) < pos := by omega

theorem rows (file bit : Nat) (hf : file < 12) (hb : bit < 8) :
    3 ≤ 3 + 8*file + bit ∧ 3 + 8*file + bit < 100 := by omega

theorem distinct (a b i j : Nat) (hi : i < 8) (hj : j < 8)
    (eq : 3 + 8*a + i = 3 + 8*b + j) : a = b ∧ i = j := by omega

theorem smoothed (zcount ocount : Nat) :
    (2*ocount+1)*2048 / (zcount+ocount+1) < 4096 := by
  apply (Nat.div_lt_iff_lt_mul (by omega)).mpr
  omega

-- Compare the adaptive term 1/scale by cross multiplication. The fixed
-- base rate cancels. Floating-point evaluation is checked by native replay.
theorem adaptive (a b : Nat) (h : a ≤ b) :
    (100*b + 65536)*a ≤ (100*a + 65536)*b := by
  simp only [Nat.add_mul, Nat.mul_assoc, Nat.mul_comm b a]
  omega

theorem spatial (i stride : Nat) (wide : 8 < stride) (ready : stride ≤ i) :
    i - stride < i ∧ i - (stride - 8) < i := by omega

structure Cost where
  mask : Nat
  spatialMode : Nat
  decisions : Nat
  main : Nat
  geo : Nat
  page : Nat
  packed : Nat
  stub : Nat
  total : Nat

def grid : List (Nat × Nat) :=
  [(0,0),(0,1),(1,0),(18,0),(20,0),(22,0),(30,0),(31,0),(31,1)]

def valid (c : Cost) : Bool :=
  c.decisions + 4948*(c.mask%2) == 18022496 &&
  c.total == c.main + c.geo + c.page + 5702 + c.packed + c.stub

def certified (cs : List Cost) (n : Nat) : Bool :=
  cs.map (fun c => (c.mask,c.spatialMode)) == grid &&
  cs.all valid && cs.any (fun c => c.total == n) &&
  cs.all (fun c => decide (n ≤ c.total))

theorem minimum {cs : List Cost} {n : Nat} (ok : certified cs n = true) :
    (∃ c ∈ cs, c.total = n) ∧ ∀ c ∈ cs, n ≤ c.total := by
  simp [certified, List.all_eq_true, List.any_eq_true] at ok
  exact ⟨ok.1.2, ok.2⟩

-- A digit 0 through 9 in ASCII has the same known high nibble.
theorem decimalPrefix (d : Nat) (h : d < 10) : (48+d)/16 = 3 := by omega

theorem omitted : 241 * (8+8+4) + 16*8 = 4948 := by decide

-- Lift the old bound only under its original assumptions. The measured
-- menu must include the old winner.
theorem union {cs : List Cost} {n old : Nat} (ok : certified cs n = true)
    (prior : Nat → Prop) (lower : ∀ p, prior p → old ≤ p)
    (control : ∃ c ∈ cs, c.total = old) (k : Nat)
    (hk : prior k ∨ ∃ c ∈ cs, c.total = k) : n ≤ k := by
  have bound := (minimum ok).2
  rcases hk with hp | ⟨c, hc, rfl⟩
  · obtain ⟨c, hc, rfl⟩ := control
    exact Nat.le_trans (bound c hc) (lower k hp)
  · exact bound c hc

end Fusion
