
namespace Sharing

-- Factor two copies of a pure ordered calculation through a common
-- implementation. No reassociation or real-number identities are needed.
theorem factor {A B C : Type} (first second shared : A → B)
    (h : ∀ x, first x = shared x) (k : ∀ x, second x = shared x)
    (use : B → B → C) (x y : A) :
    use (first x) (second y) = use (shared x) (shared y) := by
  rw [h, k]

-- The stored gain may depend on the first clipped input. Update both
-- implementations in the same order, including the history-dependent step.
theorem replay {State Input Output : Type}
    (f g : State → Input → State × Output)
    (same : ∀ s x, f s x = g s x)
    (xs : List Input) (s : State) :
    xs.foldl (fun (p : State × List Output) x =>
      ((f p.1 x).1, (f p.1 x).2 :: p.2)) (s, []) =
    xs.foldl (fun (p : State × List Output) x =>
      ((g p.1 x).1, (g p.1 x).2 :: p.2)) (s, []) := by
  rw [show f = g from funext fun a => funext (same a)]

theorem slots (i j : Nat) (hi : i < 16) (hj : j < 7) :
    i ≠ 16+j ∧ 16+j < 23 := by omega

theorem flatten (j route : Nat) (hj : j < 7) (hr : route < 256) :
    (256*j+route)/256 = j ∧ (256*j+route)%256 = route ∧
    256*j+route < 1792 ∧ route%256 = route := by omega

theorem routeByte (lg depth : Nat) (hl : lg ≤ 12) (hd : depth ≤ 7) :
    (lg*8+depth)%256 = lg*8+depth := by omega

def price (reader : Nat) := 1080 + reader + 37781 + 496255 + 4573 + 18253 - 4

-- Search visits indices in order, so ties also lose to an earlier leaf.
theorem committed (written rest incumbent : Nat)
    (stop : incumbent ≤ price written) :
    incumbent ≤ price (written + rest) := by
  unfold price at *
  omega

def readers : List Nat := [13348, 13318, 13345, 13358, 13341, 13315, 13348, 13322, 13355, 13337, 13357, 13345, 13320, 13347, 13354, 13345]

theorem ledger :
    readers.length = 16 ∧ readers[5]? = some 13315 ∧
    price 13315 = 571253 ∧ price 13315 < 571259 ∧
    readers.all (fun x => decide (price 13315 ≤ price x)) = true ∧
    13348 - 13315 ≥ 28 := by decide +kernel

end Sharing
