import Orbits
namespace OrbitGrid
open Orbits

-- Apply the coefficient before truncating toward zero.
def stepA (a : Int) (c z : Point) : Point :=
  ((a*(z.1*z.1-z.2*z.2)).tdiv 16+c.1, (a*(2*z.1*z.2)).tdiv 16+c.2)

def iter (a : Int) (c : Point) : Nat → Point → Nat × Point
  | 0,z => (0,z)
  | d+1,z =>
    if z.1*z.1 + z.2*z.2 ≤ 1024 then
      let r := iter a c d (stepA a c z)
      (r.1+1,r.2)
    else (0,z)

theorem original (c z : Point) (d : Nat) : iter 1 c d z = run c d z := by
  induction d generalizing z with
  | zero => rfl
  | succ d ih => simp only [iter, run, ih, stepA, Int.one_mul, step]

theorem bounded (a : Int) (c z : Point) (d : Nat) : (iter a c d z).1 ≤ d := by
  induction d generalizing z with
  | zero => exact Nat.le_refl _
  | succ d ih =>
    simp only [iter]
    split
    · exact Nat.succ_le_succ (ih _)
    · exact Nat.zero_le _

-- An escaped prefix fixes every larger cutoff, including its final state.
theorem stable (a : Int) (c z : Point) (d k : Nat) (h : (iter a c d z).1 < d) :
    iter a c (d+k) z = iter a c d z := by
  induction d generalizing z with
  | zero => omega
  | succ d ih =>
    rw [Nat.succ_add]
    simp only [iter] at h ⊢
    split at h <;> rename_i cond
    · simp only [if_pos cond, ih _ (Nat.lt_of_succ_lt_succ h)]
    · simp only [if_neg cond]

def route (a : Int) (d h : Nat) := (iter a (point h) d (0,0)).1

theorem safe (a : Int) (d h : Nat) (hd : d ≤ 7) : route a d h < 8 :=
  Nat.lt_succ_of_le (Nat.le_trans (bounded _ _ _ _) hd)

theorem causal (a : Int) (d h j : Nat) (e : h%1024 = j%1024) :
    route a d h = route a d j := by
  have p : point h = point j := by rw [← seedPeriod h, ← seedPeriod j, e]
  simp [route, p]

def models : List (Option (Int × Nat)) := none ::
  ([1,-1,2] : List Int).flatMap fun a => [3,6].map fun d => some (a,d)

def keys := models.flatMap fun m => [true,false].flatMap fun columns =>
  [0,87].map fun key => (m,columns,key)

theorem distinct : keys.length = 28 ∧ keys.Nodup := by decide
end OrbitGrid
