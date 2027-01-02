import Init
import Init.Omega

namespace Optimality

structure Price where
  decoder : Nat
  stream : Nat
  framing : Nat

def total (p : Price) := p.decoder + p.stream + p.framing

-- A claim is relative to an admissibility predicate (including exact recovery).
def Beaten {α : Type} (ok : α → Prop) (cost : α → Nat) (x : α) :=
  ∃ y, ok y ∧ cost y < cost x

theorem closedGap {α : Type} (ok : α → Prop) (cost : α → Nat) (x : α)
    (floor : Nat) (h : ∀ y, ok y → floor ≤ cost y) (tight : cost x ≤ floor) :
    ¬ Beaten ok cost x := by
  rintro ⟨y, hy, lt⟩
  exact (Nat.not_lt_of_ge (Nat.le_trans tight (h y hy))) lt

variable (a b : Price)

-- A residual feature has to pay for its own implementation.
theorem residual (h : b.stream + b.decoder + b.framing < a.stream)
    : total b < total a := by unfold total; omega

-- A binary conditional table fails the independence identity.
theorem dependence (n00 n01 n10 n11 : Nat)
    (h : n00*n11 ≠ n01*n10) :
    n00*(n10+n11) ≠ n10*(n00+n01) := by
  simp only [Nat.mul_add, Nat.mul_comm n10 n00, Nat.mul_comm n10 n01]
  omega

-- Squared calibration residual in one reliability bin.

theorem calibration (y n p s : Int) (h : (y+n)*p ≠ y*s) :
    0 < ((y+n)*p-y*s)*((y+n)*p-y*s) := by
  have nz : (y+n)*p-y*s ≠ 0 := by omega
  let z := (y+n)*p-y*s
  change 0 < z*z
  by_cases hz : 0 < z
  · exact Int.mul_pos hz hz
  have hn : 0 < -z := by simp only [z] at *; omega
  simpa only [Int.neg_mul_neg] using Int.mul_pos hn hn

-- One-sided descent with a certified remainder bound in fixed-point units.
theorem gradient (old new slope step error : Int)
    (bound : new ≤ old + slope*step + error)
    (neg : slope*step + error < 0) : new < old := by omega

theorem excess (h : b.stream + b.framing ≤ a.stream + a.framing)
    (d : b.decoder < a.decoder) : total b < total a := by unfold total; omega

theorem representation {α β : Type} (f : α → β) (g : β → α)
    (inv : ∀ x, g (f x) = x) (x : α) (decoded : β) (h : decoded = f x) :
    g decoded = x := by rw [h, inv]

theorem redundant {α β γ : Type} (f : α → β) (g : β → β → γ) (x : α) :
    (let y := f x; g y y) = g (f x) (f x) := rfl

-- Compare the whole suffix, including any later regressions.
theorem learning (early late early' late' overhead : Nat)
    (h : early' + overhead < early) (k : late' ≤ late) :
    early' + late' + overhead < early + late := by omega

theorem architecture {α β γ : Type} (state : α → β) (target : α → γ)
    (x y : α) (same : state x = state y) (diff : target x ≠ target y) :
    ¬ ∃ head : β → γ, ∀ z, head (state z) = target z := by
  rintro ⟨head, fits⟩
  exact diff ((fits x).symm.trans ((congrArg head same).trans (fits y)))

theorem partition (parts : List Price) (boundary : Nat)
    (h : total b + boundary < (parts.map total).sum) :
    total b < (parts.map total).sum := by omega

theorem net (h : b.stream + b.decoder + b.framing <
    a.stream + a.decoder + a.framing) : total b < total a := by
  unfold total
  omega

end Optimality

namespace Optimality

-- Fixed compute can be shared when the two paths have identical arguments.
-- Count only actual bytes removed, including any new calling convention.
theorem sharedCost (fixed duplicate call : Nat) (h : call < duplicate) :
    fixed + duplicate + call < fixed + duplicate + duplicate := by omega

-- Inverse prefix differencing on an additive integer trace.
theorem delta (prev current : Int) : prev + (current - prev) = current := by omega

-- A constant prediction head cannot fit distinct empirical conditional rates.
theorem collision (a b c d p q : Nat) (hq : q > 0)
    (h : a*d ≠ b*c) (left : p*(a+b) = a*q)
    (right : p*(c+d) = c*q) : False := by
  have he : a*(c+d)*q = c*(a+b)*q := by
    calc
      _ = a*q*(c+d) := by ac_rfl
      _ = p*(a+b)*(c+d) := by rw [left]
      _ = p*(c+d)*(a+b) := by ac_rfl
      _ = c*q*(a+b) := by rw [right]
      _ = _ := by ac_rfl
  exact dependence a b c d h (Nat.eq_of_mul_eq_mul_right hq he)

end Optimality

namespace Optimality

inductive Verdict where
  | beaten
  | minimal
  | unknown
  deriving DecidableEq

-- upper is attained, lower bounds all admissible descriptions, and the
-- incumbent is admissible. A tied search alone cannot close a gap.
def classify (inc upper lower : Nat) : Verdict :=
  if upper < inc then .beaten
  else if inc ≤ lower then .minimal
  else .unknown

theorem sound {α : Type} (ok : α → Prop) (cost : α → Nat)
    (inc best : α) (lower : Nat) (valid : ok best)
    (floor : ∀ y, ok y → lower ≤ cost y) :
    (classify (cost inc) (cost best) lower = .beaten → Beaten ok cost inc) ∧
    (classify (cost inc) (cost best) lower = .minimal → ¬ Beaten ok cost inc) := by
  unfold classify
  split
  · rename_i h
    exact ⟨fun _ => ⟨best, valid, h⟩, by simp⟩
  · split
    · rename_i h
      exact ⟨by simp, fun _ => closedGap ok cost inc lower floor h⟩
    · simp

end Optimality
