import Init

namespace Shannon.Shared

-- Each entry gives the original likelihood numerator, the replacement
-- numerator and a conservative strict saving in bits. Equal probability
-- denominators cancel. The groups must refer to disjoint event positions.
structure Entry where
  old : Nat
  new : Nat
  gain : Nat

def valid (e : Entry) := 2^e.gain * e.old < e.new

def combine (a b : Entry) : Entry :=
  ⟨a.old*b.old, a.new*b.new, a.gain+b.gain⟩

theorem joint {a b : Entry} (ha : valid a) (hb : valid b) :
    valid (combine a b) := by
  unfold valid at *
  simp only [combine, Nat.pow_add]
  calc
    _ = (2^a.gain * a.old) * (2^b.gain * b.old) := by ac_rfl
    _ ≤ a.new * (2^b.gain * b.old) := Nat.mul_le_mul_right _ (Nat.le_of_lt ha)
    _ < _ := Nat.mul_lt_mul_of_pos_left hb (by omega)

theorem block (xs : List Entry) (e : Entry) (he : valid e)
    (rest : ∀ x ∈ xs, valid x) : valid (xs.foldl combine e) := by
  induction xs generalizing e with
  | nil => exact he
  | cons x xs ih =>
    exact ih _ (joint he (rest x (by simp)))
      (fun a ha => rest a (List.mem_cons_of_mem _ ha))

theorem oneCharge (e : Entry) (cost : Nat) (he : valid e)
    (budget : cost ≤ e.gain) : 2^cost * e.old < e.new :=
  Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ (Nat.pow_le_pow_right (by decide) budget)) he

end Shannon.Shared
