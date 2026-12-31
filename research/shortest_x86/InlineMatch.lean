import Std

namespace InlineMatch
-- signed x86 result, sign-extended upper word and unsigned Ilog argument
def pack (n vote : Int) := n + 65536 * vote

theorem fields (n vote : Int) (hn : 0 ≤ n ∧ n < 65536) (hv : -1 ≤ vote ∧ vote ≤ 1) :
    (pack n vote) % 65536 = n ∧ (pack n vote) / 65536 = vote ∧
    -2147483648 ≤ pack n vote ∧ pack n vote < 2147483648 := by
  unfold pack
  omega

def route (live one next : Bool) (a b : Bool) : Int :=
  if live then 0 else if one then (if a then 1 else -1)
  else if next then (if b then 1 else -1) else 0

theorem priority (one next a b : Bool) : route true one next a b = 0 := rfl

theorem legal (live one next a b : Bool) :
    -1 ≤ route live one next a b ∧ route live one next a b ≤ 1 := by
  unfold route
  cases live <;> cases one <;> cases next <;> cases a <;> cases b <;> decide

theorem resumeSafe (ptr pos : Nat) (hp : 0 < ptr) (bound : ptr + 1 < pos)
    (src dst : Nat → UInt8) (mismatch : src ptr ≠ dst (pos-1)) :
    ptr < pos-1 ∧ 0 < ptr+1 ∧ ptr+1 < pos ∧ src ptr ≠ dst (pos-1) := by
  exact ⟨by omega, by omega, bound, mismatch⟩

-- For any deterministic teacher transition (including the Ilog read)
-- the two runs see identical low words at every step.
def replay {S : Type} (step : S → Int → Bool → S) (s : S)
    (rows : List (Int × Int × Bool)) : S :=
  rows.foldl (fun t r => step t (pack r.1 r.2.1 % 65536) r.2.2) s

theorem cached {S : Type} (step : S → Int → Bool → S) (s : S)
    (rows : List (Int × Int × Bool))
    (valid : ∀ r ∈ rows, (0 ≤ r.1 ∧ r.1 < 65536) ∧ (-1 ≤ r.2.1 ∧ r.2.1 ≤ 1)) :
    replay step s rows = rows.foldl (fun t r => step t r.1 r.2.2) s := by
  induction rows generalizing s with
  | nil => rfl
  | cons x xs ih =>
    have h := valid x (by simp)
    unfold replay
    simp only [List.foldl_cons, (fields _ _ h.1 h.2).1]
    exact ih _ (fun r hr => valid r (by simp [hr]))

end InlineMatch
