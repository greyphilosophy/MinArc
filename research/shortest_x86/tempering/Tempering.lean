import Init

namespace Tempering

/-- Context width, routing and active correction width are bounded independently. -/
structure Plan where
  contextMask : Nat
  missMask : Nat
  width : Nat
  contextBound : contextMask < 1024
  missBound : missMask < 8
  widthBound : width ≤ 16

def bank (p : Plan) (history : Nat) := 10240 + (history &&& p.contextMask)
def route (p : Plan) (misses : Nat) := misses &&& p.missMask

theorem inBank (p : Plan) (h : Nat) :
    10240 ≤ bank p h ∧ bank p h < 11264 := by
  have bound : h &&& p.contextMask ≤ p.contextMask := Nat.and_le_right
  have := p.contextBound
  unfold bank
  omega

theorem inCorrection (p : Plan) (m i : Nat) (hi : i < p.width) :
    route p m < 8 ∧ i < 16 := by
  have bound : m &&& p.missMask ≤ p.missMask := Nat.and_le_right
  have := p.missBound
  have := p.widthBound
  unfold route
  omega

/-- Learning uses the same row as prediction, before appending the error. -/
def advance (p : Plan) (m : Nat) (error : Bool) :=
  (route p m, 2*m + error.toNat)

theorem causal (p : Plan) (m : Nat) :
    (advance p m true).1 = (advance p m false).1 := rfl

/-- A split preserves word coverage and the minimum sample count. -/
theorem split (a b d : Nat) (lo : 32 + d ≤ b) (left : 32 ≤ a) :
    a + d + (b - d) = a + b ∧ 32 ≤ a + d ∧ 32 ≤ b - d := by omega

/-- Width and predictor state reset at a header. Record costs can be
    compared independently when all other records are unchanged. -/
theorem replaceRecord (before after x y : Nat) :
    before + x + after < before + y + after ↔ x < y := by omega

def price (geo main packed : Nat) :=
  (geo - 4800) + main + 4573 + (18253 - 4) + packed + 1080

theorem accounting (g m p : Nat) (h : 4800 ≤ g) :
    price g m p = g + m + p + 19102 := by
  unfold price
  omega

theorem tradeoff (g a b c d : Nat) :
    price g a b < price g c d ↔ a + b < c + d := by
  unfold price
  omega

example : price 42493 496323 13254 = 571172 := by decide
example : price 42493 496311 13267 > price 42493 496323 13254 := by decide

/-- A finite price ledger is sufficient to justify a minimum among its rows. -/
theorem finiteMin (costs : List Nat) (n : Nat)
    (witness : n ∈ costs)
    (bounds : costs.all (fun m => decide (n ≤ m)) = true) :
    n ∈ costs ∧ ∀ m ∈ costs, n ≤ m := by
  refine ⟨witness, ?_⟩
  intro m hm
  exact of_decide_eq_true (List.all_eq_true.mp bounds m hm)

/-- A reusable certificate for replacing each independent segment by the
    cheapest measured candidate, before the shared decoder is repacked. -/
theorem sumBound (xs : List (Nat × Nat)) (h : ∀ x ∈ xs, x.1 ≤ x.2) :
    (xs.map Prod.fst).sum ≤ (xs.map Prod.snd).sum := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (h x (by simp)) (ih fun y hy => h y (by simp [hy]))

end Tempering
