import Std

namespace Joint

-- Twelve IEEE-754 words. Address arithmetic moves the cursor, never
-- rounds a float. The add uses the bits of the existing 1.0 word.
def anchors := (List.range 12).map (· * 4)
def direct := [0,4,8,12,16,20,24,44]
def savings (a : Nat) (reuse : Bool) :=
  (if direct.contains a then 1 else 0) +
  (if reuse then if a = 16 then 3 else 2 else 0)

theorem coefficient :
    (anchors.all fun a => [true,false].all fun b => savings a b ≤ 4) = true ∧
    savings 16 true = 4 ∧ (127:Nat)*2^23 = 0x3f800000 := by native_decide

theorem rebase (cursor anchor target : Int) :
    cursor + anchor + (target - anchor) = cursor + target := by omega

def hist : List (Nat × Nat) :=
  [(0,17),(255,14),(199,8),(128,8),(192,6),(224,6),(248,3),(254,3),
   (231,2),(252,2),(120,1),(216,1),(56,1),(240,1),(3,1),(1,1),(15,1)]

def rot (x n : Nat) := (x * 2^n + x / 2^(8-n)) % 256
def rank (x n b : Nat) := (rot x (8-n) + 256 - b) % 256
def decode (z n b : Nat) := rot ((z+b)%256) n

theorem rotations :
    ((List.range 8).all fun n => (List.range 256).all fun x =>
      rot (rot x (8-n)) n == x) = true := by native_decide

theorem unbias (x b : Nat) (hx : x < 256) (hb : b < 256) :
    ((x + 256 - b)%256 + b)%256 = x := by omega

def op (n b : Nat) :=
  if n = 0 then if b = 0 then 0 else 3
  else 2 + (if b = 0 then 0 else 2) + (if n = 1 ∨ n = 7 then 2 else 3)

def digits (n b : Nat) := (hist.map fun p =>
  let z := rank p.1 n b
  if 0 < z ∧ z < 128 then p.2 else 2*p.2).sum

def table (n b : Nat) := 19 + op n b + digits n b

theorem tableMinimum :
    ((List.range 8).all fun n => (List.range 256).all fun b =>
      104 ≤ table n b) = true ∧ table 5 192 = 104 ∧
    digits 5 192 = 78 ∧ 48 + digits 5 192 - 16 ≤ 123 ∧
    (hist.all fun p => decode (rank p.1 5 192) 5 192 == p.1) = true := by
  native_decide

-- The cached whitespace stream ends with a closed interval of code words.
def lo := 2978887498
def hi := 3018017661

theorem endpoints :
    ([0xb18e3800,0xb18f0000,0xb2000000].zip [1,2,3] |>.all fun p =>
      decide (lo ≤ p.1 ∧ p.1 ≤ hi ∧ p.1 % 256^p.2 = 0)) = true ∧
    0 < lo ∧ hi < 256^4 := by native_decide

theorem overlapCost (n : Nat) (h : n ≤ 4) : n ≤ 12 := by omega

-- Dropping cursor constraints only relaxes the bound. The witness fits.
theorem joint (reader saving shared charge : Nat) (hr : reader ≥ 104)
    (hs : saving ≤ 4) (ho : shared ≤ charge) :
    571307 ≤ 571207 + reader + charge - shared - saving := by omega

theorem attained : 571207 + table 5 192 - savings 16 true = 571307 := by
  native_decide

-- Price by the emitted reader and by the two dispatch choices.
-- This checks the compositional premises used by joint without
-- expanding every Cartesian product.
def extra (n : Nat) := if n = 0 then 0 else 12

theorem sideLower :
    ((List.range 5).all fun n => n ≤ extra n) = true := by native_decide

theorem certified (n b a k : Nat) (reuse : Bool) (hn : n < 8)
    (hb : b < 256) (ha : a ∈ anchors) (hk : k < 5) :
    571307 ≤ 571207 + table n b + extra k - k - savings a reuse := by
  have ht := tableMinimum.1
  have hs := coefficient.1
  have ho := sideLower
  simp only [List.all_eq_true, List.mem_range, decide_eq_true_eq] at ht hs ho
  apply joint
  · exact ht n hn b hb
  · exact hs a ha reuse (by cases reuse <;> simp)
  · exact ho k hk

end Joint
