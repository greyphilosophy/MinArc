import Std

/-!
Precision search for an inclusive binary arithmetic coder.

These theorems apply to natural-number arithmetic. The size bounds identify
where the corresponding unsigned native operations fit. The final checker
uses measured byte prices. No assumption equates the sum of independent
histogram losses with the rounded length of a terminated arithmetic stream.
-/
namespace Precision

def weight (p : Nat) := 2*p+1

def denominator (k : Nat) := 2^(k+1)

def split (lo hi p k : Nat) := lo + (hi-lo)*weight p/denominator k

def splitQR (lo hi p k : Nat) :=
  let d := denominator k
  let span := hi-lo
  lo + weight p * (span/d) + (weight p * (span%d))/d

theorem denom_pos (k : Nat) : 0 < denominator k := Nat.pow_pos (by decide)

theorem weight_lt {p k : Nat} (hp : p < 2^k) : weight p < denominator k := by
  unfold weight denominator
  rw [Nat.pow_succ]
  omega

theorem product_fits {lo hi p k : Nat} (hh : hi < 2^32)
    (hk : k ≤ 30) (hp : p < 2^k) : (hi-lo)*weight p < 2^64 := by
  have hw : weight p ≤ 2^31 := Nat.le_trans (Nat.le_of_lt (weight_lt hp))
    (Nat.pow_le_pow_right (by decide) (Nat.succ_le_succ hk))
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul (show hi-lo ≤ 2^32 by omega) hw)
    (by decide)

theorem nonempty {lo hi p k : Nat} (h : lo < hi) (hp : p < 2^k) :
    lo ≤ split lo hi p k ∧ split lo hi p k < hi := by
  have q : (hi-lo)*weight p/denominator k < hi-lo :=
    (Nat.div_lt_iff_lt_mul (denom_pos k)).mpr
      (Nat.mul_lt_mul_of_pos_left (weight_lt hp) (Nat.sub_pos_of_lt h))
  unfold split
  generalize (hi-lo)*weight p/denominator k = n at *
  omega

-- Decompose only the span. The right-hand expression also justifies the
-- independent reader's quotient-and-remainder formulation.
theorem quotient_remainder (span w d : Nat) (hd : 0 < d) :
    span*w/d = w*(span/d) + w*(span%d)/d := by
  calc
    span*w/d = w*(span%d + d*(span/d))/d := by
      rw [Nat.mod_add_div, Nat.mul_comm span]
    _ = (w*(span%d) + d*(w*(span/d)))/d := by
      rw [Nat.mul_add, ← Nat.mul_assoc w d, Nat.mul_comm w d, Nat.mul_assoc d w]
    _ = _ := by rw [Nat.add_mul_div_left _ _ hd, Nat.add_comm]

theorem same_cut (lo hi p k : Nat) : split lo hi p k = splitQR lo hi p k := by
  unfold split splitQR
  rw [quotient_remainder _ _ _ (denom_pos k), Nat.add_assoc]

def child (lo hi p k : Nat) (b : Bool) : Nat × Nat :=
  if b then (lo, split lo hi p k) else (split lo hi p k + 1, hi)

def inChild (lo hi p k x : Nat) (b : Bool) : Prop :=
  (child lo hi p k b).1 ≤ x ∧ x ≤ (child lo hi p k b).2

def decode (lo hi p k x : Nat) : Bool := decide (x ≤ splitQR lo hi p k)

theorem decode_iff {lo hi p k x : Nat} (hx : lo ≤ x ∧ x ≤ hi) (b : Bool) :
    inChild lo hi p k x b ↔ decode lo hi p k x = b := by
  cases b <;> simp [inChild, child, decode, same_cut] <;> omega

theorem unique_bit {lo hi p k x : Nat} (hx : lo ≤ x ∧ x ≤ hi) :
    inChild lo hi p k x (decode lo hi p k x) ∧
    ∀ b, inChild lo hi p k x b → b = decode lo hi p k x :=
  ⟨(decode_iff hx _).mpr rfl, fun b h => ((decode_iff hx b).mp h).symm⟩

/- Each bin has a finite nonempty menu of quantized output levels.
A level's nonnegative integer price can include any local storage charge.
A shared fixed cost may be added once. Coupling across bins needs a
different optimizer and is excluded by the additive objective below. -/

structure Choice where
  level : Nat
  cost : Nat
  deriving DecidableEq, Repr

structure Bin where
  first : Choice
  rest : List Choice
  deriving Repr

def pick (a : Choice) : List Choice → Choice
  | [] => a
  | x :: xs =>
    let q := pick x xs
    if a.cost ≤ q.cost then a else q

theorem pick_optimal (a : Choice) (xs : List Choice) :
    pick a xs ∈ a :: xs ∧ ∀ b ∈ a :: xs, (pick a xs).cost ≤ b.cost := by
  induction xs generalizing a with
  | nil => simp [pick]
  | cons x xs ih =>
    obtain ⟨hm,hl⟩ := ih x
    simp only [pick, List.mem_cons] at *
    split
    · next h =>
        refine ⟨Or.inl rfl, ?_⟩
        intro b hb
        rcases hb with rfl | hb
        · exact Nat.le_refl _
        · exact Nat.le_trans h (hl b hb)
    · next h =>
        refine ⟨Or.inr hm, ?_⟩
        intro b hb
        rcases hb with rfl | hb
        · exact Nat.le_of_lt (Nat.lt_of_not_ge h)
        · exact hl b hb

def solve (bins : List Bin) := bins.map (fun bin => pick bin.first bin.rest)

def loss (xs : List Choice) := (xs.map Choice.cost).sum

inductive Admissible : List Bin → List Choice → Prop
  | nil : Admissible [] []
  | cons {bin : Bin} {bins : List Bin} {c : Choice} {cs : List Choice}
      (mem : c ∈ bin.first :: bin.rest) (tail : Admissible bins cs) :
      Admissible (bin::bins) (c::cs)

theorem attainable (bins : List Bin) : Admissible bins (solve bins) := by
  induction bins with
  | nil => exact .nil
  | cons b _ ih => exact .cons (pick_optimal b.first b.rest).1 ih

theorem direct_minimum {bins : List Bin} {xs : List Choice} (h : Admissible bins xs)
    (fixedCost : Nat) : fixedCost + loss (solve bins) ≤ fixedCost + loss xs := by
  apply Nat.add_le_add_left
  induction h with
  | nil => exact Nat.le_refl _
  | @cons bin bins c cs mem _ ih =>
    exact Nat.add_le_add ((pick_optimal bin.first bin.rest).2 c mem) ih

/- Components of each measured full executable. No prediction about the
compressibility of linked code is needed to compare physical prices. -/

structure Row where
  id : Nat
  mainBytes : Nat
  readerBytes : Nat
  loader : Nat
  deriving DecidableEq, Repr

def other := 37781 + 5702 + 18275

def Row.bytes (r : Row) := r.mainBytes + r.readerBytes + r.loader + other

def Minimum (xs : List Row) (win : Row) : Prop :=
  win ∈ xs ∧ ∀ r ∈ xs, win.bytes ≤ r.bytes

def check (xs : List Row) (win : Row) :=
  decide (win ∈ xs) && xs.all (fun r => decide (win.bytes ≤ r.bytes))

theorem checked {xs : List Row} {win : Row} (h : check xs win = true) :
    Minimum xs win := by
  simpa [check, Minimum, List.all_eq_true] using h

theorem exact_minimum {X : Type} {decodeExecutable : Nat → Option X} {target : X}
    {xs : List Row} {win : Row} (m : Minimum xs win)
    (h : decodeExecutable win.id = some target) :
    decodeExecutable win.id = some target ∧
    ∀ r ∈ xs, decodeExecutable r.id = some target → win.bytes ≤ r.bytes :=
  ⟨h, fun r hr _ => m.2 r hr⟩

end Precision
