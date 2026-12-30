import Std

/-! Mathematical invariants for General's JX01 region experiment.
    Packet measurements and native entropy coders are external to this model. -/
namespace JointGeneral

-- Highest supporting suffix owns the symbol. A lower suffix can assign
-- mass only to symbols left over after all higher orders have been visited.
def fresh (seen words : List Nat) := words.filter fun x => !(seen.contains x)
theorem exclusion (seen words : List Nat) (x : Nat) :
    x ∈ fresh seen words ↔ x ∈ words ∧ x ∉ seen := by
  simp [fresh]

theorem disjoint_orders (seen first second : List Nat) (x : Nat)
    (h : x ∈ fresh seen first) : x ∉ fresh (seen ++ fresh seen first) second := by
  intro hx
  exact ((exclusion _ _ _).mp hx).2 (List.mem_append.mpr (Or.inr h))

inductive Tree where
  | leaf (frequency : Nat)
  | branch (zero one : Tree)

def mass : Tree → Nat
  | .leaf n => n + 1
  | .branch l r => mass l + mass r

theorem supported (t : Tree) : 0 < mass t := by
  induction t <;> simp [mass] <;> omega

def binary (l r : Tree) :=
  min 65535 (max 1 ((65536 * mass r + mass (.branch l r) / 2) / mass (.branch l r)))

theorem ppm_bounds (l r : Tree) : 1 ≤ binary l r ∧ binary l r ≤ 65535 := by
  unfold binary
  omega

-- Conditional residual rows and clipping at the shared inverse-odds table.
theorem bank_address (bank index : Nat) (h : bank < 13) :
    bank * 512 + index % 512 < 13*512 := by omega

def mix (base ppm correction : Int) :=
  4096 + min 4096 (max (-4096) (14*base + 2*ppm + correction))

theorem table_safe (a b c : Int) : 0 ≤ mix a b c ∧ mix a b c ≤ 8192 := by
  unfold mix
  omega

theorem prediction_paths : 5 + 13 = 18 := rfl

-- Escape, uppercase and formatting codes have distinct unambiguous inverses.
inductive Token where
  | literal (byte : Nat)
  | capital (lower : Nat)
  | escape | crlf | spaces

def emit : Token → List Nat
  | .literal x => [x]
  | .capital x => [27,x]
  | .escape => [27,27]
  | .crlf => [27,1]
  | .spaces => [27,2]

def valid : Token → Prop
  | .literal x => x ≠ 27
  | .capital x => 97 ≤ x ∧ x ≤ 122
  | _ => True

def expand : Token → List Nat
  | .literal x => [x]
  | .capital x => [x-32]
  | .escape => [27]
  | .crlf => [13,10]
  | .spaces => [32,32]

def undo : List Nat → List Nat
  | [] => []
  | 27::x::xs => (if x = 27 then [27] else if x = 1 then [13,10]
      else if x = 2 then [32,32] else [x-32]) ++ undo xs
  | x::xs => x :: undo xs

theorem undo_token (t : Token) (xs : List Nat) (h : valid t) :
    undo (emit t ++ xs) = expand t ++ undo xs := by
  cases t with
  | literal x =>
    simp only [valid] at h
    simp [emit,expand,undo,h]
  | capital x =>
    simp only [valid] at h
    have a : x ≠ 27 := by omega
    have b : x ≠ 1 := by omega
    have c : x ≠ 2 := by omega
    simp [emit,expand,undo,a,b,c]
  | escape | crlf | spaces => simp [emit,expand,undo]

theorem undo_stream (ts : List Token) (h : ∀ t ∈ ts, valid t) :
    undo (ts.flatMap emit) = ts.flatMap expand := by
  induction ts with
  | nil => rfl
  | cons t ts ih =>
    simp only [List.flatMap_cons, undo_token t _ (h t (by simp))]
    rw [ih (fun x hx => h x (by simp [hx]))]

-- The row flip acts on full rows. The tap indexes stay behind the target.
theorem flip_rows (rows y : Nat) (hy : y < rows) :
    rows - 1 - (rows - 1 - y) = y := by omega

theorem earlier (i width rows shift : Nat) (hw : 8 ≤ width)
    (hr : 1 ≤ rows) (hs : shift ≤ 8) (hi : i ≥ rows * (8 * width) - shift) :
    i - (rows * (8 * width) - shift) < i := by
  have h := Nat.mul_le_mul_right (8*width) hr
  omega

-- Signed residual ranks and adaptive updates. Both sides advance from
-- the reconstructed original rank. No accuracy hypothesis on the fit.
def zig (d : Int) : Nat := if d < 0 then (-2*d-1).toNat else (2*d).toNat
def unzig (n : Nat) : Int := if n%2 = 0 then (n/2 : Nat) else -((n/2 : Nat) : Int)-1

theorem numeric_inverse (x prediction : Int) :
    prediction + unzig (zig (x-prediction)) = x := by
  unfold zig unzig
  split <;> split <;> omega

variable {S : Type}
def encode (predict : S → Int) (step : S → Int → S) : S → List Int → List Nat
  | _, [] => []
  | s, x::xs => zig (x-predict s) :: encode predict step (step s x) xs

def decode (predict : S → Int) (step : S → Int → S) : S → List Nat → List Int
  | _, [] => []
  | s, z::zs =>
    let x := predict s + unzig z
    x :: decode predict step (step s x) zs

theorem adaptive_inverse (predict : S → Int) (step : S → Int → S)
    (s : S) (xs : List Int) :
    decode predict step s (encode predict step s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp [encode,decode,numeric_inverse,ih]

-- Each group starts fresh. A row identifies one representation/model pair.
structure Offer where
  route : Nat
  predictor : Nat
  bytes : Nat

def best (raw : Nat) (rows : List Offer) :=
  rows.foldl (fun x y => min x y.bytes) raw

theorem best_bound (rows : List Offer) (raw : Nat) :
    best raw rows ≤ raw ∧ ∀ x ∈ rows, best raw rows ≤ x.bytes := by
  induction rows generalizing raw with
  | nil => simp [best]
  | cons y ys ih =>
    obtain ⟨h,h'⟩ := ih (min raw y.bytes)
    refine ⟨Nat.le_trans h (Nat.min_le_left _ _), ?_⟩
    intro x hx
    rcases List.mem_cons.mp hx with rfl | hx
    · exact Nat.le_trans h (Nat.min_le_right _ _)
    · exact h' x hx

-- Search over the product of all priced alternatives for a fixed plan.
abbrev Group := Nat × List Offer
def prices (gs : List Group) := gs.map fun g => best g.1 g.2

theorem product_minimum (gs : List Group) (choice : Group → Offer)
    (ok : ∀ g ∈ gs, choice g ∈ g.2 ∨ (choice g).bytes = g.1) :
    (prices gs).sum ≤ (gs.map fun g => (choice g).bytes).sum := by
  induction gs with
  | nil => simp [prices]
  | cons g gs ih =>
    have h : best g.1 g.2 ≤ (choice g).bytes := by
      rcases ok g (by simp) with h | h
      · exact (best_bound g.2 g.1).2 _ h
      · rw [h]
        exact (best_bound g.2 g.1).1
    exact Nat.add_le_add h (ih (fun x hx => ok x (by simp [hx])))

def wire (spans : Nat) (groups : List Nat) :=
  48 + 40 + 13 + 8*spans + 10*groups.length + groups.sum

theorem guard (prior spans : Nat) (groups : List Nat) :
    min prior (wire spans groups) ≤ prior := Nat.min_le_left _ _

theorem installed (prior spans extra : Nat) (groups : List Nat) :
    min prior (wire spans groups) + extra < prior ↔
    wire spans groups + extra < prior := by omega
end JointGeneral
