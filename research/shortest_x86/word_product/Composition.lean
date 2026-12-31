import Std

namespace Composition
-- Vocabulary rule × learned word classes × column layout.
abbrev Key := Fin 3 × Bool × Bool
def rules : Vector String 3 := #v["cross4096","count4096","large"]
def model (k : Key) := rules[k.1] ++ if k.2.1 then "+classes" else ""
def label (k : Key) := model k ++ if k.2.2 then ":columns" else ":plain"
def domain : List Key := (List.finRange 3).flatMap fun i =>
  [(i,true,true),(i,true,false),(i,false,true),(i,false,false)]
theorem covers : ∀ k : Key, k ∈ domain := by
  have h : ∀ i : Fin 3, i ∈ List.finRange 3 := by decide
  rintro ⟨i,a,b⟩
  cases a <;> cases b <;> simp [domain,h]

def fixed := 61369
def pending (seen : Key → Option Nat) (limit : Nat) :=
  domain.filter fun k => (seen k).isNone && decide (fixed < limit)
theorem outstanding (seen : Key → Option Nat) (limit : Nat) (k : Key) :
    k ∈ pending seen limit ↔ seen k = none ∧ fixed < limit := by
  simp [pending,covers k]

def jobs (rows : List (String × Nat)) (limit : Nat) :=
  (pending (fun k => rows.lookup (label k)) limit).map model
end Composition

namespace Composition

theorem dispatch (rows : List (String × Nat)) (limit : Nat) (k : Key)
    (missing : rows.lookup (label k) = none) (room : fixed < limit) :
    model k ∈ jobs rows limit :=
  List.mem_map.mpr ⟨k, (outstanding _ _ _).mpr ⟨missing,room⟩, rfl⟩

-- Unknown prices retain the fixed charge, including when no builds were submitted.
def bound (rows : List (String × Nat)) (k : Key) :=
  (rows.lookup (label k)).getD fixed

def closed (rows : List (String × Nat)) (limit : Nat) :=
  domain.all fun k => decide (limit ≤ bound rows k)

theorem minimum (rows : List (String × Nat)) (winner : Key) (price : Key → Nat)
    (valid : Key → Prop) (ok : valid winner)
    (sound : ∀ k, bound rows k ≤ price k)
    (exactWinner : price winner = bound rows winner)
    (done : closed rows (bound rows winner) = true) :
    valid winner ∧ ∀ k, price winner ≤ price k := by
  refine ⟨ok, fun k => ?_⟩
  rw [exactWinner]
  exact Nat.le_trans (of_decide_eq_true (List.all_eq_true.mp done k (covers k))) (sound k)

theorem refute (price : Key → Nat) (valid : Key → Prop) (old new : Key)
    (ok : valid new) (better : price new < price old) :
    ¬ (∀ k, valid k → price old ≤ price k) :=
  fun h => Nat.not_le_of_lt better (h new ok)

example : closed [] (fixed+1) = false := by decide
example : (jobs [] (fixed+1)).length = 12 := by decide
end Composition
