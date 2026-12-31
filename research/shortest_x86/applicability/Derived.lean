import Init
namespace Derived

def price (n k e : Nat) :=
  3 + (n*(k + (if k < 8 then 1 else 0)) + (8-k)*e + 7)/8

-- Rearrange the strict description-length target into an exception budget.
theorem budget (n k e cap : Nat) (room : 4 ≤ cap) :
    price n k e < cap ↔
    n*(k + (if k < 8 then 1 else 0)) + (8-k)*e ≤ 8*(cap-4) := by
  unfold price
  omega

theorem monotone (n k a b : Nat) (h : a ≤ b) : price n k a ≤ price n k b := by
  have := Nat.mul_le_mul_left (8-k) h
  unfold price
  omega

theorem interval (n k seen missed actual : Nat)
    (lo : seen ≤ actual) (hi : actual ≤ seen + missed) :
    price n k seen ≤ price n k actual ∧
    price n k actual ≤ price n k (seen+missed) :=
  ⟨monotone _ _ _ _ lo, monotone _ _ _ _ hi⟩

theorem combine (a b x y c d : Nat)
    (left : a ≤ x ∧ x ≤ b) (right : c ≤ y ∧ y ≤ d) :
    min a c ≤ min x y ∧ min x y ≤ min b d := by omega

theorem classify (lo actual hi incumbent : Nat)
    (sound : lo ≤ actual ∧ actual ≤ hi) :
    (incumbent ≤ lo → incumbent ≤ actual) ∧ (hi < incumbent → actual < incumbent) := by
  omega

-- Independent block choices pay three bytes per block over the best
-- fixed comparator's byte-rounded payload, even without future blocks.
theorem regret (chosen competitor : List Nat) (h : chosen.sum ≤ competitor.sum) :
    (chosen.map (fun x => x+3)).sum ≤ competitor.sum + 3*chosen.length := by
  have eq : (chosen.map (fun x => x+3)).sum = chosen.sum + 3*chosen.length := by
    clear h
    induction chosen with
    | nil => simp
    | cons a xs ih => simp only [List.map_cons,List.sum_cons,List.length_cons,ih]; omega
  omega
end Derived

namespace Derived

inductive Competes : List Nat → List Nat → Prop where
| empty : Competes [] []
| step : x ≤ y → Competes xs ys → Competes (x::xs) (y::ys)

theorem switching (chosen other : List Nat) (h : Competes chosen other) :
    (chosen.map (fun x => x+3)).sum ≤ other.sum + 3*chosen.length := by
  apply regret
  induction h with
  | empty => exact Nat.le_refl _
  | step h _ ih => exact Nat.add_le_add h ih

end Derived
