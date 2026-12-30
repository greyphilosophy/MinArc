import Std

namespace MinArc.Training

-- One signed lane. Magnitudes are taken before shifting so -32768 is safe.
def half (x : Int) : Int := if x < 0 then -((-x)/2) else x/2
def Safe (limit : Nat) (xs : List Int) := ∀ x ∈ xs, x.natAbs ≤ limit

-- The native loop rescales the entire vector if even one lane is unsafe.
def guard (limit : Nat) : Nat → List Int → List Int
  | 0, xs => xs
  | fuel+1, xs => if xs.all (fun x => decide (x.natAbs ≤ limit)) then xs
                  else guard limit fuel (xs.map half)

theorem shrink (x : Int) : (half x).natAbs = x.natAbs / 2 := by
  unfold half
  split <;> omega

theorem enough (c fuel : Nat) (xs : List Int) (h : Safe (c * 2^fuel) xs) :
    Safe c (guard c fuel xs) := by
  induction fuel generalizing xs with
  | zero => simpa [guard] using h
  | succ k ih =>
    rw [guard]
    split
    · rename_i ok
      simpa [List.all_eq_true,Safe] using ok
    · apply ih
      intro y hy
      obtain ⟨x,hx,rfl⟩ := List.mem_map.mp hy
      have b := h x hx
      rw [Nat.pow_succ, ← Nat.mul_assoc] at b
      rw [shrink]
      omega

theorem guardSafe (c : Nat) (hc : 512 ≤ c) (xs : List Int) (h : Safe 32768 xs) :
    Safe c (guard c 6 xs) := by
  apply enough
  intro x hx
  have := h x hx
  change x.natAbs ≤ c * 64
  omega

theorem sumBound (xs : List Int) (c : Nat) (h : Safe c xs) :
    xs.sum.natAbs ≤ xs.length * c := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have a := h x (by simp)
    have b := ih (fun y hy => h y (by simp [hy]))
    rw [List.sum_cons,List.length_cons,Nat.succ_mul]
    omega

-- Any partial sum of contributions to the same lane, in any order.
theorem partialSafe (xs : List Int) (k : Nat) (n : xs.length ≤ k)
    (h : Safe (32767/k) xs) : -32767 ≤ xs.sum ∧ xs.sum ≤ 32767 := by
  have b := Nat.le_trans (sumBound xs _ h)
    (Nat.le_trans (Nat.mul_le_mul_right _ n) (Nat.mul_div_le 32767 k))
  omega

def fire (recovery : Nat) (advantage : Int) : Bool :=
  decide ((if recovery = 0 then 16 else 4) * 4096 < advantage)

-- Policy 13 reads the previous recovery state before it updates the timer.
def advance (recovery : Nat) (peak : Int) :=
  if recovery > 0 then recovery-1 else if fire recovery peak then 4 else 0

theorem fourWindows (a b c d : Int) : advance (advance (advance (advance 4 a) b) c) d = 0 := by
  rfl

def benefit (losses : List (Int × Int)) :=
  (losses.map (fun p => p.1 - p.2)).sum

theorem difference (xs : List (Int × Int)) :
    benefit xs = (xs.map Prod.fst).sum - (xs.map Prod.snd).sum := by
  unfold benefit
  induction xs with
  | nil => simp
  | cons a xs ih => simp only [List.map_cons,List.sum_cons]; omega

theorem feedbackCriterion (xs : List (Int × Int)) (r : Nat) :
    fire r (benefit xs) = true ↔
    (xs.map Prod.snd).sum + (if r = 0 then 65536 else 16384) < (xs.map Prod.fst).sum := by
  rw [difference]
  by_cases h : r = 0 <;> simp [fire,h] <;> omega

-- State includes unfinished windows, counters, history and model parameters.
-- Only the persistent update stream is flattened, never frame-local fits.
variable {S A : Type}
def train (step : S → A → S) (s : S) (frames : List (List A)) :=
  frames.foldl (fun t frame => frame.foldl step t) s

theorem carry (step : S → A → S) (s : S) (frames : List (List A)) :
    train step s frames = frames.flatten.foldl step s := by
  induction frames generalizing s with
  | nil => rfl
  | cons frame rest ih =>
    simp only [List.flatten_cons,List.foldl_append]
    exact ih (frame.foldl step s)

-- A positive local signal does not bound the cost of a changed future state.
theorem reversal (penalty : Nat) :
    ∃ old soft future : Nat, soft + 16 < old ∧ old + penalty < soft + future :=
  ⟨17,0,18+penalty,by omega⟩

end MinArc.Training
