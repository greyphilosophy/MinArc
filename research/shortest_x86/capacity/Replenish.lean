import Std
namespace MinArc.Replenish

structure Slot where
  tag : Nat
  guess : UInt8
  level : Nat

def update (s : Slot) (tag : Nat) (b : UInt8) (fast : Bool) : Slot :=
  let p := if fast then 3 else 1
  if s.tag = tag ∧ s.level ≠ 0 ∧ s.guess = b then
    {s with level := min 7 (s.level+1)}
  else if s.level > p then {s with level := s.level-p}
  else ⟨tag,b,1⟩

-- 1. Any shared deterministic history transition (including hash and clock).
theorem sync {S : Type} (step : S → UInt8 → S) (a b : S) (h : a=b)
    (xs ys : List UInt8) (same : xs=ys) :
    xs.foldl step a = ys.foldl step b := by
  subst b; subst ys; rfl

-- 2. A write leaves every other slot intact, with a fixed address space.
def write {n : Nat} (t : Fin n → Slot) (i : Fin n) (v : Slot) :=
  fun j : Fin n => if j = i then v else t j

theorem capacity {n : Nat} (t : Fin n → Slot) (i : Fin n) (v : Slot) :
    write t i v i = v ∧ ∀ j, j ≠ i → write t i v j = t j := by
  simp [write]; intros; contradiction

-- 3. Confidence tiers are bounded. A hit never demotes a valid resident.
theorem promote (s : Slot) (fast : Bool) (lo : 0 < s.level) (hi : s.level ≤ 7) :
    s.level ≤ (update s s.tag s.guess fast).level ∧
    (update s s.tag s.guess fast).level ≤ 7 := by
  simp [update,Nat.ne_of_gt lo]; omega

-- 4. Vacancies and exhausted collisions admit the incoming continuation.
theorem refill (s : Slot) (t : Nat) (b : UInt8) (f : Bool)
    (miss : ¬(s.tag=t ∧ s.level ≠ 0 ∧ s.guess=b))
    (weak : s.level ≤ if f then 3 else 1) :
    update s t b f = ⟨t,b,1⟩ := by
  simp [update,miss,Nat.not_lt.mpr weak]

-- 5. Adaptive demotion is at least as strong on retained misses.
theorem decay (s : Slot) (t : Nat) (b : UInt8)
    (miss : ¬(s.tag=t ∧ s.level ≠ 0 ∧ s.guess=b)) (h : 3 < s.level) :
    (update s t b true).level + 2 = (update s t b false).level := by
  have one : 1 < s.level := by omega
  simp [update,miss,h,one]
  omega

-- 6. Phrase extensions by an observed suffix preserve expansion.
inductive Phrase where
  | seed (bytes : List UInt8)
  | more (prior : Phrase) (byte : UInt8)

def expand : Phrase → List UInt8
  | .seed xs => xs
  | .more p b => expand p ++ [b]

theorem discover (p : Phrase) (xs : List UInt8) :
    expand (xs.foldl Phrase.more p) = expand p ++ xs := by
  induction xs generalizing p with
  | nil => simp
  | cons b xs ih => simp [ih,expand]

-- 7. Conditional target tracking. For integer histogram L1 distance,
-- strict improvement outside tolerance gives a finite hitting bound.
theorem tracking (d : Nat → Nat) (tol : Nat)
    (progress : ∀ i, tol < d i → d (i+1) < d i) :
    ∃ i ≤ d 0, d i ≤ tol := by
  by_cases h : ∃ i ≤ d 0, d i ≤ tol
  · exact h
  have high : ∀ i ≤ d 0, tol < d i := by
    intro i hi
    exact Nat.lt_of_not_ge (fun le => h ⟨i,hi,le⟩)
  have bound : ∀ i ≤ d 0, d i + i ≤ d 0 := by
    intro i
    induction i with
    | zero => simp
    | succ i ih =>
      intro hi
      have hh : i ≤ d 0 := by omega
      have := progress i (high i hh)
      specialize ih hh
      omega
  have := bound (d 0) (Nat.le_refl _)
  have := high (d 0) (Nat.le_refl _)
  omega

-- 8. Signed predictive utility telescopes without clipping regressions.
def utility (xs : List (Int × Int)) := (xs.map fun x => x.1-x.2).sum

theorem cumulative (xs : List (Int × Int)) :
    utility xs = (xs.map Prod.fst).sum - (xs.map Prod.snd).sum := by
  unfold utility
  induction xs with
  | nil => rfl
  | cons a xs ih => simp only [List.map_cons,List.sum_cons]; omega

-- 9. Surviving strength under consecutive misses, before re-admission.
def remaining (p s : Nat) : Nat → Nat
  | 0 => s
  | n+1 => remaining p s n - p

theorem recovery (p s n : Nat) : remaining p s n = s - n*p := by
  induction n with
  | zero => simp [remaining]
  | succ n ih => rw [remaining,ih,Nat.succ_mul,Nat.sub_sub]

theorem regime (s : Nat) (h : s ≤ 7) :
    remaining 3 s 3 = 0 ∧ remaining 1 s 7 = 0 := by
  rw [recovery,recovery]; omega

-- 10. No serialized table. Reader growth must be covered by stream savings.
theorem net (r a b delta : Nat) :
    r + delta + b < r + a ↔ delta + b < a := by omega
end MinArc.Replenish

namespace MinArc.Replenish
def clock (n : Nat) (hit : Bool) := n - n/64 + (if hit then 0 else 64)

theorem boundedClock (n : Nat) (h : n ≤ 4096) (hit : Bool) :
    clock n hit ≤ 4096 := by
  unfold clock
  split <;> omega

theorem boundedLevel (s : Slot) (tag : Nat) (b : UInt8) (f : Bool)
    (h : s.level ≤ 7) :
    1 ≤ (update s tag b f).level ∧ (update s tag b f).level ≤ 7 := by
  cases f <;> simp [update] <;> repeat' first | split | omega | simp_all
end MinArc.Replenish
