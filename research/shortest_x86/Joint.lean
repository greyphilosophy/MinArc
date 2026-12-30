import Std

namespace Joint

-- 1. Rename the raw pre-inverse-transform bytes, including escapes.
def rename (text : Bool) (x : BitVec 8) : BitVec 8 :=
  if text && (x == 128 || x == 129) then x ^^^ 1 else x

theorem inverse (t : Bool) (x : BitVec 8) : rename t (rename t x) = x := by
  unfold rename
  bv_decide

theorem exactStream (t : Bool) (xs : List (BitVec 8)) :
    (xs.map (rename t)).map (rename t) = xs := by
  induction xs <;> simp_all [inverse]

-- 2. One snapshot of a chosen subset of the character state. The parameter
-- 'cut' counts completed files, so file zero is included at either cut.
def checkpoint {S A : Type} (step : S → A → S) (init : S) (cut : Nat) (files : List A) :=
  (files.take cut).foldl step init

theorem prefixOnly {S A : Type} (step : S → A → S) (s : S) (books tail : List A) :
    checkpoint step s books.length (books ++ tail) = books.foldl step s := by
  simp [checkpoint]

theorem twoCuts {S A : Type} (step : S → A → S) (s : S) (a b : A) (xs : List A) :
    checkpoint step s 2 (a::b::xs) = step (checkpoint step s 1 (a::b::xs)) b := by
  rfl

def restore {S : Type} (current : S) (saved : Option S) (discard : Bool) :=
  if discard then (current, none) else (saved.getD current, saved)

theorem stable {S : Type} (a b saved : S) :
    restore a (some saved) false = restore b (some saved) false ∧
    restore a (some saved) true = (a, none) := by simp [restore]

-- 3. A serial operand both reads and advances the context counter.
-- A literal does neither. All hash arguments are narrowed to eight bits.
def field (serial : Bool) (k : Nat) : BitVec 8 × Nat :=
  if serial then (BitVec.ofNat 8 (k+1), k+1) else (4, k)

theorem sparse (k : Nat) :
    field true (k+2) = (BitVec.ofNat 8 (k+3),k+3) ∧
    field false (k+2) = (4,k+2) ∧
    (field true (k+2)).2 = (field false (k+2)).2+1 := by
  simp [field]

-- 4. Rhatushnyak and Skibinski calibrations share the same update history.
-- A blend may be priced off-line when updates use the true label only.
def blend (a b w : Nat) := ((4-w)*a + w*b)/4

theorem lawful (a b w : Nat) (ha : a < 4096) (hb : b < 4096) (hw : w ≤ 4) :
    blend a b w < 4096 ∧ blend a b 0 = a ∧ blend a b 4 = b := by
  unfold blend
  have h := Nat.add_le_add (Nat.mul_le_mul_left (4-w) (show a ≤ 4095 by omega))
    (Nat.mul_le_mul_left w (show b ≤ 4095 by omega))
  simp only [Nat.sub_zero, Nat.zero_mul, Nat.add_zero, Nat.sub_self, Nat.zero_add]
  omega

def observations {S : Type} (step : S → Bool → S) (output : S → Nat) (s : S) :
    List Bool → List (Nat × Bool)
  | [] => []
  | y::ys => (output s, y) :: observations step output (step s y) ys

theorem paired {S : Type} (step : S → Bool → S) (a b : S → Nat)
    (w : Nat) (s : S) (ys : List Bool) :
    observations step (fun x => blend (a x) (b x) w) s ys =
    List.zipWith (fun i j => (blend i.1 j.1 w, i.2))
      (observations step a s ys) (observations step b s ys) := by
  induction ys generalizing s with
  | nil => rfl
  | cons y ys ih => simp [observations,List.zipWith,ih]

theorem split (lo hi p : Nat) (hl : lo < hi) (hp : p < 4096) :
    lo + (hi-lo)*(2*p+1)/8192 < hi := by
  have h := Nat.mul_lt_mul_of_pos_left (show 2*p+1 < 8192 by omega)
    (show 0 < hi-lo by omega)
  omega

-- The encoder uses a wide product. The decoder splits the span into a
-- quotient and remainder to avoid requiring that product at replay.
theorem midpoint (span weight : Nat) :
    span*weight/8192 = span/8192*weight + span%8192*weight/8192 := by
  calc
    _ = (8192*(span/8192) + span%8192)*weight/8192 := by rw [Nat.div_add_mod]
    _ = _ := by rw [Nat.add_mul, Nat.mul_assoc, Nat.mul_add_div (by decide)]

theorem label (lo hi p x : Nat) (bit : Bool)
    (h : if bit then x ≤ lo + (hi-lo)*(2*p+1)/8192
         else lo + (hi-lo)*(2*p+1)/8192 < x) :
    decide (x ≤ lo + ((hi-lo)/8192*(2*p+1) + (hi-lo)%8192*(2*p+1)/8192)) = bit := by
  rw [← midpoint]
  cases bit <;> simp_all

-- 5. The incoming bit for a previous row is fetched after advancing the
-- history cursor. Byte features use the origin before the byte is decoded.
def lag (row : Nat) := 216*row-1

theorem scanlines (row : Nat) (h : 1 ≤ row) : lag row + 1 = 216*row := by
  unfold lag
  omega

def push (r : BitVec 32) (y : BitVec 1) := r+r+y.zeroExtend 32

theorem rolling (r : BitVec 32) (y : BitVec 1) :
    (push r y).extractLsb' 0 1 = y ∧
    (push r y).extractLsb' 1 31 = r.extractLsb' 0 31 := by
  unfold push
  bv_decide

def boundary (sk : Bool) := if sk then (216,217) else (217,432)
example : boundary true ≠ boundary false := by decide

-- Check entire linked prices. No separately minimized term is substituted.
def grid := (List.range 6).flatMap fun i => (List.range 5).map fun j => (i,j)

theorem covers (i j : Nat) (hi : i < 6) (hj : j < 5) : (i,j) ∈ grid :=
  List.mem_flatMap.mpr ⟨i,List.mem_range.mpr hi,
    List.mem_map.mpr ⟨j,List.mem_range.mpr hj,rfl⟩⟩

def best (prices : List Nat) (n : Nat) :=
  prices.contains n && prices.all (fun p => decide (n ≤ p))

theorem cheapest (prices : List Nat) (n : Nat) (h : best prices n = true) :
    n ∈ prices ∧ ∀ p ∈ prices, n ≤ p := by
  simpa [best,List.all_eq_true] using h

end Joint
