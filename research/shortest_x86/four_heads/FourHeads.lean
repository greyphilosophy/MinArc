import Std

namespace MinArc.FourHeads

-- Four disjoint state blocks. The projection reads the complete domain.
def offset (head lane : Nat) := 512 * head + lane

theorem layout (h i : Nat) (hh : h < 4) (hi : i < 512) :
    offset h i < 2048 ∧ offset h i / 512 = h ∧ offset h i % 512 = i := by
  unfold offset
  omega

theorem cover (j : Nat) (hj : j < 2048) :
    j / 512 < 4 ∧ j % 512 < 512 ∧ offset (j / 512) (j % 512) = j := by
  unfold offset
  omega

theorem disjoint (a b i j : Nat) (different : a ≠ b)
    (hi : i < 512) (hj : j < 512) : offset a i ≠ offset b j := by
  unfold offset
  omega

-- Scaled linear projection before adding context and squashing.
-- Each row has all 2048 learned coefficients plus four residual taps.
-- This is an integer specification of the dependencies, not an assertion
-- of associativity for floating-point addition.
def taps (x : Nat → Int) (i : Nat) :=
  x (offset 0 i) + x (offset 1 i) + x (offset 2 i) + x (offset 3 i)

def projected (x : Nat → Int) (w : Nat → Nat → Int) (i : Nat) :=
  4 * ((List.range 2048).map (fun j => w i j * x j)).sum + taps x i

theorem access (x y : Nat → Int) (w : Nat → Nat → Int) (i : Nat)
    (hi : i < 80) (same : ∀ j < 2048, x j = y j) :
    projected x w i = projected y w i := by
  have ht (h : Nat) (hh : h < 4) : x (offset h i) = y (offset h i) :=
    same _ (layout h i hh (by omega)).1
  have hd : (List.range 2048).map (fun j => w i j * x j) =
      (List.range 2048).map (fun j => w i j * y j) := by
    exact List.map_congr_left fun j hj => by rw [same j (List.mem_range.mp hj)]
  unfold projected taps
  rw [hd, ht 0 (by decide), ht 1 (by decide), ht 2 (by decide), ht 3 (by decide)]

-- A delimiter updates the projection from the saved word-start state.
-- Both encoder and decoder may have different later scratch buffers.
def update (w : Nat → Nat → Int) (snapshot step : Nat → Int) (i j : Nat) :=
  w i j + step i * snapshot j

theorem sameUpdate (w : Nat → Nat → Int) (x y delta : Nat → Int)
    (same : ∀ j < 2048, x j = y j) (i j : Nat) (hj : j < 2048) :
    update w x delta i j = update w y delta i j := by
  unfold update
  rw [same j hj]

-- One-based alternate slot for an even vocabulary, including 22000.
def alt (half id : Nat) := if id ≤ half then id + half else id - half

theorem paired (half id : Nat) (lo : 1 ≤ id) (hi : id ≤ 2*half) :
    1 ≤ alt half id ∧ alt half id ≤ 2*half ∧ alt half id ≠ id ∧
    alt half (alt half id) = id := by
  unfold alt
  split <;> split <;> omega

-- A deterministic causal state machine emits identical forecasts from
-- identical recovered prefixes, including both heads and vocabulary state.
def replay {S B P : Type} (predict : S → P) (learn : S → B → S)
    (s : S) : List B → List P
  | [] => []
  | b :: bs => predict s :: replay predict learn (learn s b) bs

theorem causal {S B P : Type} (predict : S → P) (learn : S → B → S)
    (s : S) (prefixBits : List B) (x y : B) (xs ys : List B) :
    (replay predict learn s (prefixBits ++ x :: xs)).take (prefixBits.length+1) =
    (replay predict learn s (prefixBits ++ y :: ys)).take (prefixBits.length+1) := by
  induction prefixBits generalizing s with
  | nil => simp [replay]
  | cons b bs ih => simp [replay, ih (learn s b)]

end MinArc.FourHeads
