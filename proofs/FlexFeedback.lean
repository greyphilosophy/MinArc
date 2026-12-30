import Std

/-! Byte accounting and semantic selection for General's Flex portfolio.
    Decoding hypotheses refer to complete files. The native fitter is external. -/
namespace FlexFeedback

def shared (model payload regions : Nat) :=
  48 + 40 + 12 + model + payload + 37 * regions

def independent (members : List Nat) :=
  48 + members.sum + 40 * members.length

theorem sharing_break_even (xs : List Nat) (m p r : Nat) :
    shared m p r < independent xs ↔
    52 + m + p + 37*r < xs.sum + 40*xs.length := by
  unfold shared independent
  omega

theorem feedback_break_even (m p m' p' r : Nat) :
    shared m' p' r < shared m p r ↔ m' + p' < m + p := by
  unfold shared
  omega

-- Frozen adaptive offsets. g is the fixed-point gradient, h the curvature.
structure Moment where
  g : Int
  h : Int

def observe (q y : Int) : Moment :=
  ⟨q - 65536*y, q*(65536-q)⟩

def merge (a b : Moment) : Moment := ⟨a.g+b.g, a.h+b.h⟩

theorem valid_curvature (q y : Int) (lo : 0 ≤ q) (hi : q ≤ 65536) :
    0 ≤ (observe q y).h := Int.mul_nonneg lo (by omega)

def quadratic (m : Moment) (d : Int) := 2*65536*m.g*d + m.h*d*d

theorem aggregate_loss (a b : Moment) (d : Int) :
    quadratic (merge a b) d = quadratic a d + quadratic b d := by
  simp only [quadratic, merge, Int.mul_add, Int.add_mul]
  omega

-- Feedback compares the recomputed, serialized results, irrespective of the proxy.
abbrev Wire := List UInt8
def choose (a b : Wire) := if b.length < a.length then b else a

theorem exact_cost (a b : Wire) :
    (choose a b).length = min a.length b.length := by
  unfold choose
  split <;> omega

theorem preserves (decode : Wire → Option Wire) (raw a b : Wire)
    (ha : decode a = some raw) (hb : decode b = some raw) :
    decode (choose a b) = some raw := by
  unfold choose
  split <;> assumption

def compete (incumbent : Wire) (offers : List Wire) :=
  offers.foldl choose incumbent

theorem portfolio (decode : Wire → Option Wire) (raw : Wire)
    (xs : List Wire) (ok : ∀ x ∈ xs, decode x = some raw)
    (a : Wire) (ha : decode a = some raw) :
    decode (compete a xs) = some raw ∧
    (compete a xs).length ≤ a.length ∧
    ∀ x ∈ xs, (compete a xs).length ≤ x.length := by
  induction xs generalizing a with
  | nil => simp [compete, ha]
  | cons x xs ih =>
    have hx := ok x (by simp)
    obtain ⟨h, le, rest⟩ := ih (fun y hy => ok y (by simp [hy]))
      (choose a x) (preserves decode raw a x ha hx)
    rw [exact_cost] at le
    refine ⟨h, Nat.le_trans le (Nat.min_le_left _ _), ?_⟩
    intro y hy
    rcases List.mem_cons.mp hy with rfl | hmem
    · exact Nat.le_trans le (Nat.min_le_right _ _)
    · exact rest y hmem

end FlexFeedback

namespace FlexFeedback

-- Arithmetic checks on the measured stream offers. The file sizes here
-- are inputs from the benchmark, not facts about native execution.
theorem calgary :
    shared 129606 681672 1 = 811415 ∧
    shared 122028 681275 1 = 803440 ∧
    shared 129606 681672 1 - shared 122028 681275 1 = 7975 ∧
    min (48 + 40 + 654269) (min 811415 (min 805681 803440)) = 654357 := by
  decide

theorem canterbury :
    shared 61479 378400 1 = 440016 ∧
    shared 57126 377874 1 = 435137 ∧
    shared 61479 378400 1 - shared 57126 377874 1 = 4879 ∧
    min (48 + 40 + 362380) (min 440016 (min 437567 435137)) = 362468 := by
  decide

end FlexFeedback
