import proofs.Primitives

/- Stateful coding. Both sides advance on the recovered symbol.
   This covers arbitrary causal tables, including a separate byte
   permutation for each previous delta. -/
namespace MinArc.Guild.History

variable {S A : Type}

def trans (code : S → A → A) (next : S → A → S) (s : S) : List A → List A
  | [] => []
  | x :: xs => code s x :: trans code next (next s x) xs

def restore (inv : S → A → A) (next : S → A → S) (s : S) : List A → List A
  | [] => []
  | y :: ys => inv s y :: restore inv next (next s (inv s y)) ys

theorem lossless (code inv : S → A → A) (next : S → A → S)
    (ok : ∀ s x, inv s (code s x) = x) (s : S) (xs : List A) :
    restore inv next s (trans code next s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp only [trans, restore, ok, ih]

open MinArc.V1

-- Motion ranks the delta using the preceding original delta.
theorem motion (rank unrank : UInt8 → UInt8 → UInt8)
    (tables : ∀ d x, unrank d (rank d x) = x) (xs : Bytes) :
    scan 0 (restore unrank (fun _ d => d) 0
      (trans rank (fun _ d => d) 0 (delta 0 xs))) = xs := by
  rw [lossless _ _ _ tables, scan_delta]

def xorDelta (prev : UInt8) : Bytes → Bytes
  | [] => []
  | x :: xs => (x ^^^ prev) :: xorDelta x xs

theorem xor_restore (prev : UInt8) (xs : Bytes) :
    xorScan prev (xorDelta prev xs) = xs := by
  induction xs generalizing prev with
  | nil => rfl
  | cons x xs ih =>
    have h : x ^^^ prev ^^^ prev = x := by bv_decide
    simp only [xorDelta, xorScan, h, ih]

theorem v1_xor (xs : Bytes) (stack : List Bytes) :
    step 15 (xorDelta 0 xs, stack) = some (xs, stack) := by
  change some (xorScan 0 (xorDelta 0 xs), stack) = _
  rw [xor_restore]

-- Oldest first. Initial zeros preserve the initial literal bytes.
def advance (s : Bytes) (x : UInt8) := s.drop 1 ++ [x]

def residual (predict : Bytes → UInt8) (s : Bytes) (x : UInt8) :=
  x - predict s

def recover (predict : Bytes → UInt8) (s : Bytes) (r : UInt8) :=
  r + predict s

theorem lag_recovery (predict : Bytes → UInt8) (lag : Nat) (xs : Bytes) :
    restore (recover predict) advance (List.replicate lag 0)
      (trans (residual predict) advance (List.replicate lag 0) xs) = xs :=
  lossless _ _ _ (fun _ _ => UInt8.sub_add_cancel _ _) _ _

def oldest (s : Bytes) := s.headD 0

theorem stride4 (xs : Bytes) :
    restore (recover oldest) advance [0,0,0,0]
      (trans (residual oldest) advance [0,0,0,0] xs) = xs :=
  lag_recovery oldest 4 xs

-- For a pointwise previous-block predictor the history has 256 entries.
-- Unlike byte permutations, these functions need not be injective.
def blockResidual (table : UInt8 → UInt8) :=
  trans (residual (table ∘ oldest)) advance (List.replicate 256 0)

theorem block_recovery (table : UInt8 → UInt8) (xs : Bytes) :
    restore (recover (table ∘ oldest)) advance (List.replicate 256 0)
      (blockResidual table xs) = xs :=
  lag_recovery _ 256 xs

theorem same_table (f g : UInt8 → UInt8) (h : ∀ x, f x = g x) :
    blockResidual f = blockResidual g := by rw [funext h]

-- With an unchanged suffix the intermediate symbol stream must agree.
theorem replace_inside {X Y Z W : Type} (before : X → Y) (suffix : Z → W)
    (f g : Y → Z) (h : ∀ y, f y = g y) :
    suffix ∘ f ∘ before = suffix ∘ g ∘ before := by rw [funext h]

end MinArc.Guild.History
