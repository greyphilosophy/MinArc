import Std

namespace Positional

-- Little endian mathematically. The executable consumes the reverse order.
def value (b : Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => x + b * value b xs

theorem reconstruct (n b x : Nat) (hb : 0 < b) (hx : x ≤ n)
    (h : n % b = x % b) (xs : List Nat)
    (hi : value b xs = (n-x)/b) : value b (x :: xs) = n := by
  have hz : (n-x) % b = 0 := by
    have e := Nat.mod_add_div n b
    have f := Nat.mod_add_div x b
    have l : x / b ≤ n / b := (Nat.le_div_iff_mul_le hb).mpr (by rw [Nat.mul_comm]; omega)
    rw [show n-x = b * (n/b - x/b) by rw [Nat.mul_sub]; omega]
    simp
  simp only [value, hi]
  have := Nat.mod_add_div (n-x) b
  omega

theorem termination (n b x : Nat) (hn : 0 < n) (hb : 1 < b) :
    (n-x)/b < n :=
  by
    by_cases h : n-x = 0
    · simp [h, hn]
    · exact Nat.lt_of_lt_of_le (Nat.div_lt_self (by omega) hb) (Nat.sub_le n x)

-- Each branch is the digit charge plus the optimal suffix charge.
def cheapest : List Nat → Nat → Nat
  | [], cap => cap
  | c :: cs, cap => min c (cheapest cs cap)

theorem digitMinimum (cs : List Nat) (cap z : Nat) :
    z ≤ cheapest cs cap ↔ z ≤ cap ∧ ∀ c ∈ cs, z ≤ c := by
  induction cs with
  | nil => simp [cheapest]
  | cons c cs ih => simp [cheapest, Nat.le_min, ih, and_left_comm]

theorem attained (cs : List Nat) (cap : Nat) :
    cheapest cs cap ∈ cap :: cs := by
  induction cs with
  | nil => simp [cheapest]
  | cons c cs ih =>
    by_cases h : c ≤ cheapest cs cap
    · simp [cheapest, Nat.min_eq_left h]
    · rw [cheapest, Nat.min_eq_right (by omega)]
      simp only [List.mem_cons] at *
      exact ih.imp_right Or.inr

theorem dominance (b : Nat) (xs ys : List Nat) (same : value b xs = value b ys)
    (cost : List Nat → Nat) (h : cost xs ≤ cost ys) (tail : Nat → Nat) :
    cost xs + tail (value b xs) ≤ cost ys + tail (value b ys) := by
  rw [same]
  omega

-- Even with redundant byte digits a smaller base cannot exceed the
-- all-255 base-256 capacity at the same depth.
theorem capacity (b : Nat) (hb : b ≤ 256) (xs : List Nat)
    (bytes : ∀ x ∈ xs, x < 256) : value b xs < 256 ^ xs.length := by
  induction xs with
  | nil => simp [value]
  | cons x xs ih =>
    have h := ih (fun y hy => bytes y (by simp [hy]))
    have hx := bytes x (by simp)
    have m := Nat.mul_le_mul_right (value b xs) hb
    simp only [value, List.length_cons, Nat.pow_succ]
    omega

def words : List Nat := [0,255,65280,65479,199,15139008,7929824,3234316543,
  1095225082108,3347087615,0,36306839779991776,63680,248,14155776,0,16744647,
  224,13106688,0,65535,14464,240,4276551808,12634104,1022,50945,15,49407,
  16711680,4278190080,255]

def digits (n : Nat) : List Nat :=
  if n < 256 then [n] else n % 256 :: digits (n / 256)
termination_by n
decreasing_by exact Nat.div_lt_self (by omega) (by decide)

def stream := words.flatMap digits

theorem widths : stream.length = 76 ∧
    words.all (fun n => value 256 (digits n) == n &&
      (n == 0 || decide (256 ^ ((digits n).length - 1) ≤ n))) = true := by
  native_decide

-- Inverse scales for 1, 3, 5, 9 modulo 256.
def scales : List (Nat × Nat) := [(1,1),(3,171),(5,205),(9,57)]

def price (k inv r : Nat) (signed : Bool) : Nat :=
  let code := if k = 1 then (if r = 0 then 19 else 22) else 23
  571207 + code + (stream.map fun x =>
    let z := ((x + 256 - r) * inv) % 256
    if z = 0 then 2 else
    if signed then (if z < 64 ∨ 192 ≤ z then 1 else 2)
    else (if z < 128 then 1 else 2)).sum

def prices := scales.flatMap fun p => (List.range 256).flatMap fun r =>
  [price p.1 p.2 r false, price p.1 p.2 r true]

theorem binaryMinimum : prices.length = 2048 ∧
    cheapest prices 571320 = 571314 ∧ price 1 1 185 false = 571314 := by
  native_decide

-- A nonempty row for zero is required too. Each row is a byte-digit
-- expansion of the corresponding word. Token escapes can only add bytes.
def fits (b n : Nat) (xs : List Nat) : Prop :=
  xs ≠ [] ∧ (∀ x ∈ xs, x < 256) ∧ value b xs = n

theorem rowFloor (b n : Nat) (xs : List Nat) (hb : b ≤ 256)
    (h : fits b n xs) (hw : n = 0 ∨ 256 ^ ((digits n).length - 1) ≤ n) :
    (digits n).length ≤ xs.length := by
  obtain ⟨hn, hx, he⟩ := h
  cases hw with
  | inl hz =>
    rw [hz]
    have nz : 0 < xs.length := List.length_pos_iff.mpr hn
    rw [show (digits 0).length = 1 by native_decide]
    exact nz
  | inr hw =>
    have hcap := capacity b hb xs hx
    by_cases hl : (digits n).length ≤ xs.length
    · exact hl
    · have hp := Nat.pow_le_pow_right (show 0 < 256 by decide)
          (show xs.length ≤ (digits n).length - 1 by omega)
      omega

inductive Rows (b : Nat) : List Nat → List (List Nat) → Prop where
  | nil : Rows b [] []
  | cons {n xs ns rows} : fits b n xs → Rows b ns rows → Rows b (n :: ns) (xs :: rows)

theorem tokenFloor (b : Nat) (hb : b ≤ 256) (ns : List Nat) (rows : List (List Nat))
    (h : Rows b ns rows)
    (w : ∀ n ∈ ns, n = 0 ∨ 256 ^ ((digits n).length - 1) ≤ n) :
    (ns.flatMap digits).length ≤ rows.flatten.length := by
  induction h with
  | nil => simp
  | @cons n xs ns rows fit _ ih =>
    have first := rowFloor b n xs hb fit (w n (by simp))
    have rest := ih (fun m hm => w m (by simp [hm]))
    simp only [List.flatMap_cons, List.length_append, List.flatten_cons]
    omega

-- Every multiplication reader uses 31 bytes and at least one token per digit.
theorem jointMinimum (other : List Nat)
    (floor : ∀ n ∈ other, 571207 + 31 + 76 ≤ n) :
    cheapest other (cheapest prices 571320) = 571314 := by
  rw [binaryMinimum.2.1]
  apply Nat.le_antisymm
  · exact ((digitMinimum other 571314 _).mp (Nat.le_refl _)).1
  · exact (digitMinimum other 571314 _).mpr ⟨Nat.le_refl _, floor⟩

end Positional

namespace Positional

theorem multiplyFloor (b : Nat) (hb : b ≤ 255) (rows : List (List Nat))
    (h : Rows b words rows) (escapes : Nat) :
    571314 ≤ 571207 + 31 + rows.flatten.length + escapes := by
  have w : ∀ n ∈ words, n = 0 ∨ 256 ^ ((digits n).length - 1) ≤ n := by
    intro n hn
    have hw := List.all_eq_true.mp widths.2 n hn
    simp at hw
    exact hw.2
  have bound := tokenFloor b (by omega) words rows h w
  have hs : (words.flatMap digits).length = 76 := widths.1
  omega

end Positional

namespace Positional

def columns (t : Fin 256 → Fin 4 → UInt8) (field : Fin 4) (state : Fin 256) :=
  t state field

theorem sameTransition (t : Fin 256 → Fin 4 → UInt8) (s : Fin 256) (f : Fin 4) :
    columns t f s = t s f := rfl

def layouts : List Nat := [13218, 13208, 13478, 13442, 13403]

-- Prefix measurements are external inputs. All layouts retain the same
-- masks, fixed packet and feasible cursor bounds.
theorem alignedMinimum :
    cheapest (layouts.map (fun prefixBytes => 1080 + prefixBytes + 557016)) 571320 =
      571304 := by decide

theorem combinedFloor (prefixBytes readerAndTokens : Nat)
    (hp : prefixBytes ∈ layouts) (hr : 107 ≤ readerAndTokens) :
    571304 ≤ 973 + readerAndTokens + prefixBytes + 557016 := by
  simp [layouts] at hp
  omega

end Positional
