namespace Factor

-- Ordered calculation, including the clipped value carried into correction.
def stage {A B : Type} (clip : A → A) (gain : A → B) (x : A) :=
  (clip x, gain (clip x))

theorem shared {A B : Type} (clip : A → A) (gain : A → B)
    (correct : A → A) (x : A) :
    let first := stage clip gain x
    (first.2, (stage clip gain (correct first.1)).2) =
      (gain (clip x), gain (clip (correct (clip x)))) := by rfl

theorem extraSlot (i : Nat) (h : i < 16) : i ≠ 16 ∧ i < 17 := by omega

def price (packed : Nat) := 1080 + packed + 37781 + 496323 + 4573 + 18253 - 4

theorem cold (inc written suffix : Nat) (stop : inc ≤ written) :
    price inc ≤ price (written + suffix) := by
  unfold price
  omega

def readers : List Nat := [13233, 13235, 13233, 13236, 13259, 13238, 13257, 13238]

theorem ledger :
    readers.length = 8 ∧ readers.head? = some 13233 ∧ price 13233 = 571239 ∧
    readers.all (fun n => decide (price 13233 ≤ price n)) = true ∧
    readers[2]? = some 13233 := by decide +kernel

end Factor
