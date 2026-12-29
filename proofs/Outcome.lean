import proofs.Bank

namespace MinArc.Outcome

-- OCM4 joint numerical profile. Signed arithmetic right shifts are floor division.
def clip (n x : Int) := max (-n) (min n x)
def q12 (x : Int) := (x+2048)/4096

structure Fit where
  gain : Int
  delta : Fin 4 → Int

def combine (fit : Fit) (base : Int) (x : Fin 4 → Int) :=
  clip 4096 (base + q12 (((List.finRange 4).map fun j => fit.delta j * x j).sum))

def stage (z weight : Int) :=
  clip 4096 (z + (if z ≥ 0 then 1 else -1) * (weight / 4096))

def learnError (w z prob bit : Int) :=
  clip 2097152 (w + ((if z ≥ 0 then 1 else -1) * (bit*65536-prob))/16)

structure Guide where
  slope : Int
  phase : Int
  prefixBias : Int

def guided (g : Guide) (z : Int) :=
  clip 4096 (z + (clip 96 (z / 16) * g.slope)/65536 + g.phase/4096 + g.prefixBias/4096)

def ocm4 (fit : Fit) (base : Int) (x : Fin 4 → Int) (w₁ w₂ : Int) (g : Option Guide) :=
  let z := stage (stage (combine fit base x) w₁) w₂
  let y := clip 4096 (q12 (z * fit.gain))
  match g with
  | none => y
  | some v => guided v y

theorem bounded (f : Fit) (z : Int) (x : Fin 4 → Int) (a b : Int) (g : Option Guide) :
    -4096 ≤ ocm4 f z x a b g ∧ ocm4 f z x a b g ≤ 4096 := by
  cases g <;> simp only [ocm4, guided, clip] <;> omega

-- Adaptive5 mask 31. lg is floor log2 with lg 0 = 0.
def precision (evidence : Nat) := min 24 (12 + (evidence+1).log2 / 2)
def fraction (visits : Nat) := min 8 (visits.log2 / 2)
def limit (a b : Nat) :=
  if min a b * 64 < a+b then 262144 else if min a b * 8 < a+b then 32768 else 4096
def gapBits (seen lo hi : Nat) :=
  if seen < 8 then 0 else if seen < 64 then 1 else if hi-lo ≤ lo then 3 else 2
def gapBucket (age seen lo hi : Nat) :=
  let k := age.log2
  let b := gapBits seen lo hi
  if age < 16 then age else 16 + (k-4)*8 + (age / 2^(k-b) % 2^b) * (8 / 2^b)

def rescale (a b : Nat) :=
  if a+b ≥ limit a b then (a/2,b/2) else (a,b)

theorem counter_bound (a b : Nat) (h : a+b ≤ 262144) :
    (rescale a b).1 + (rescale a b).2 + 1 ≤ 262144 := by
  have l : limit a b ≤ 262144 := by unfold limit; split <;> first | omega | (split <;> omega)
  unfold rescale
  split <;> omega

def radix (choice : Fin 4) := 2 ^ choice.val
def radixCost (old loss : Nat) := old + loss - old / 256

theorem partitions_byte (choice : Fin 4) :
    (8 / radix choice) * radix choice = 8 := by
  revert choice
  decide +kernel

def mixerUpdate (visits : Nat) (w err feature : Int) :=
  let b := fraction visits
  let unit : Int := 2^(14-b)
  clip 16777216 (w + ((err*feature + unit/2)/unit)*2^(8-b))

def adaptive5 (base dot : Int) := clip 4096 (base + dot / 1048576)

def quantize (evidence a : Nat) :=
  let d := precision evidence
  let den := a + 262144
  min (2^d-1) ((a*2^d + den/2)/den) * 2^(30-d)

theorem grid (e a : Nat) : 12 ≤ precision e ∧ precision e ≤ 24 ∧
    2^(30-precision e) ∣ quantize e a := by
  refine ⟨?_, ?_, ?_⟩
  · unfold precision; omega
  · exact Nat.min_le_left _ _
  · exact Nat.dvd_mul_left _ _

-- 12 fixed bytes, two flags, ten fit bytes, one rate, four 2-bit
-- instructions per byte. Adaptive5 appends a single mask byte.
def header (n : Nat) (adaptive : Bool) :=
  25 + (((n+8191)/8192+3)/4) + (if adaptive then 1 else 0)

def packed (n : Nat) (adaptive : Bool) (arithmetic : Nat) :=
  143 + 48 + 40 + header n adaptive + arithmetic

theorem break_even (n p q : Nat) :
    packed n true q < packed n false p ↔ q+1 < p := by
  simp only [packed, header, ↓reduceIte, Bool.false_eq_true]
  omega

theorem choose (prior ocm adapt : Nat) :
    let best := Bank.cheapest prior [ocm,adapt]
    best ∈ [prior,ocm,adapt] ∧ best ≤ prior ∧ best ≤ ocm ∧ best ≤ adapt := by
  have h := Bank.minimum prior [ocm,adapt]
  exact ⟨h.1,h.2 _ (by simp),h.2 _ (by simp),h.2 _ (by simp)⟩

#print axioms bounded
#print axioms counter_bound
#print axioms partitions_byte
#print axioms grid
#print axioms break_even
#print axioms choose
end MinArc.Outcome

namespace MinArc.Outcome

-- Four big-endian two-bit instructions per byte. Missing slots use zero.
def actions (a b c d : Fin 4) := 64*a.val + 16*b.val + 4*c.val + d.val

theorem unpack (a b c d : Fin 4) :
    let x := actions a b c d
    x < 256 ∧ x/64 = a.val ∧ (x/16)%4 = b.val ∧ (x/4)%4 = c.val ∧ x%4 = d.val := by
  unfold actions
  omega

def learnGuide (g : Guide) (action : Fin 4) (z err : Int) : Guide :=
  if action.val = 0 then g else
    let shift := 9 - 2*action.val
    ⟨clip 524288 (g.slope + clip 96 (z/16)*err / 2^(shift+7)),
     clip 2097152 (g.phase + err / 2^shift),
     clip 2097152 (g.prefixBias + err / 2^(shift-2))⟩

-- Project a context lookup onto the cells read for the next bit.
-- The native context hashes and numeric predictor supply these inputs.
structure Lookup where
  initial : Int
  features : Fin 4 → Int
  weight₁ : Int
  weight₂ : Int
  guide : Option Guide

def forecast (f : Fit) (l : Lookup) :=
  ocm4 f l.initial l.features l.weight₁ l.weight₂ l.guide

def ticks : Nat → Nat
  | 0 => 1073741824
  | i+1 => let v := ticks i; v + (v*2843+524288)/1048576

def probability (z : Int) (depth : Nat) :=
  let a := ticks z.natAbs / 4096
  let den := a+262144
  let q := min (2^depth-1) ((a*2^depth + den/2)/den) * 2^(30-depth)
  if z < 0 then 2^30-q else q

theorem adaptive_grid (z : Int) (e : Nat) (h : 0 ≤ z) :
    probability z (precision e) = quantize e (ticks z.natAbs / 4096) := by
  simp [probability, quantize, Int.not_lt.mpr h]

variable {S A : Type}
structure Profile (S A : Type) where
  fit : Fit
  lookup : S → Lookup
  evidence : A → S → Nat
  dot : A → S → Int
  baseUpdate : S → Bool → S
  extraUpdate : A → S → Bool → A

def predict (m : Profile S A) (adaptive : Bool) (s : S × A) :=
  let z := forecast m.fit (m.lookup s.1)
  if adaptive then probability (adaptive5 z (m.dot s.2 s.1)) (precision (m.evidence s.2 s.1))
  else probability z 16

def advance (m : Profile S A) (s : S × A) (x : Bool) :=
  (m.baseUpdate s.1 x, m.extraUpdate s.2 s.1 x)

-- Arithmetic traces record the probability consumed with each recovered bit.
-- Arithmetic interval packing itself is tested against the reference packets.
def trace (m : Profile S A) (a : Bool) : S × A → List Bool → List (Nat × Bool)
  | _, [] => []
  | s, x :: xs => (predict m a s,x) :: trace m a (advance m s x) xs

def replay (m : Profile S A) (a : Bool) :
    S × A → List (Nat × Bool) → Option (List Bool × (S × A))
  | s, [] => some ([],s)
  | s, (p,x) :: rest =>
    if p = predict m a s then
      (replay m a (advance m s x) rest).map (fun (xs,r) => (x :: xs,r))
    else none

theorem synchronized (m : Profile S A) (a : Bool) (s : S × A) (xs : List Bool) :
    replay m a s (trace m a s xs) = some (xs,xs.foldl (advance m) s) := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp [trace, replay, ih]

-- The same observed prefix fixes the base trajectory independent of profile.
theorem projected (m : Profile S A) (s : S × A) (xs : List Bool) :
    (xs.foldl (advance m) s).1 = xs.foldl m.baseUpdate s.1 := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => exact ih _

#print axioms unpack
#print axioms synchronized
#print axioms projected
end MinArc.Outcome
