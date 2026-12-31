
namespace Learning

-- Integer masses with a common denominator. No claims about float rounding.
def history (s : Nat) (miss : Bool) := (2*s + miss.toNat) % 16

theorem escapeIndex (s : Nat) (miss : Bool) : history s miss < 16 :=
  Nat.mod_lt _ (by decide)

theorem escapeSplit (root retained novel : Nat) (h : retained + novel = root)
    (known fallback scale : Nat) (k : known = scale) (f : fallback = scale) :
    retained * known + novel * fallback = root * scale := by
  rw [k, f, ← Nat.add_mul, h]

-- A direct-mapped ghost slot only changes on an eviction in its bucket.
abbrev Ghost := Nat → Option (Nat × Int)
def save (m : Ghost) (tag : Nat) (bias : Int) : Ghost :=
  fun i => if i = tag % 8192 then some (tag,bias) else m i

def recall (m : Ghost) (tag : Nat) : Option Int :=
  match m (tag % 8192) with
  | none => none
  | some (t,b) => if t = tag then some b else none

theorem hit (m : Ghost) (tag : Nat) (b : Int) :
    recall (save m tag b) tag = some b := by simp [recall, save]

theorem collision (m : Ghost) (a b : Nat) (v : Int)
    (h : a % 8192 = b % 8192) (ne : b ≠ a) :
    recall (save m b v) a = none := by simp [recall, save, h, ne]

-- For a matched word, cancellation of the common delimiter factor
-- leaves fallback * totalDelimiterMass versus the exact spelling mass.
theorem posterior (word fallback other delim : Nat) :
    fallback * delim * other + word * delim =
    (fallback * other + word) * delim := by
  rw [Nat.add_mul, Nat.mul_right_comm fallback delim other]

theorem credit (w f : Nat) (positive : 0 < w + f) :
    w ≤ w + f ∧ f ≤ w + f ∧ (w + f) - f = w ∧ w + f ≠ 0 := by omega

-- Shared suffix buckets commute under exact updates.
def bump (m : Nat → Int) (i : Nat) (e : Int) :=
  fun j => m j + if i = j then e else 0

theorem pool (m : Nat → Int) (i : Nat) (a b : Int) :
    bump (bump m i a) i b = bump m i (a+b) := by
  funext j
  by_cases h : i = j <;> simp [bump,h,Int.add_assoc]

def width (j uses : Nat) := if j ≠ 0 ∧ uses < 3 then 8 else 32

theorem grow (j a b : Nat) (h : a ≤ b) :
    width j a ≤ width j b ∧ width j b ≤ 32 := by
  unfold width
  split <;> split <;> omega

def step (s : Nat) (miss : Bool) := (s*15 + 240*miss.toNat)/16

theorem regime (s : Nat) (h : s ≤ 240) (miss : Bool) :
    step s miss ≤ 240 ∧ step s miss / 64 < 4 := by
  cases miss <;> simp [step] <;> omega

-- Interpolate two binary distributions, with the same weight on both bits.
theorem blend (a b t d : Nat) (ha : a ≤ d) (hb : b ≤ d) (ht : t ≤ d) :
    ((d-t)*a + t*b) + ((d-t)*(d-a) + t*(d-b)) = d*d := by
  rw [Nat.add_add_add_comm, ← Nat.mul_add, ← Nat.mul_add,
      Nat.add_sub_of_le ha, Nat.add_sub_of_le hb, ← Nat.add_mul, Nat.sub_add_cancel ht]

theorem disjoint (age byte : Nat) (h : age < 32) (v : byte < 256) :
    age < 32 + byte / 16 ∧ 32 + byte / 16 < 48 := by omega

theorem breakEven (oldMain newMain oldPacked newPacked fixed : Nat) :
    newMain + newPacked + fixed < oldMain + oldPacked + fixed ↔
    newMain + newPacked < oldMain + oldPacked := by omega

end Learning
