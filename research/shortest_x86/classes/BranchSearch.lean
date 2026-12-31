import Pruning

namespace BranchSearch
open Pruning

-- A family may combine component minima from mutually incompatible
-- candidates to obtain a bound. Only a complete program can witness it.
structure Parts where
  loader : Nat
  reader : Nat
  main : Nat
  picture : Nat

def price (x : Parts) :=
  x.loader + x.reader + x.main + x.picture + 37781 + 4573 - 4

def below (a b : Parts) :=
  a.loader ≤ b.loader ∧ a.reader ≤ b.reader ∧
  a.main ≤ b.main ∧ a.picture ≤ b.picture

theorem admissible (a b : Parts) (h : below a b) : price a ≤ price b := by
  unfold below at h
  unfold price
  omega

-- Restrict to programs for one target. No equality of predictor updates
-- or of raster states is required across distinct complete alternatives.
theorem cut {α : Type} (decode : Nat → Option α) (target : α)
    (cost : Nat → Parts) (subtree : List Nat) (lb : Parts) (start w : Nat)
    (valid : decode w = some target)
    (bound : ∀ j ∈ subtree, below lb (cost j) ∧ start ≤ j)
    (prune : wins (price (cost w)) w (price lb) start) :
    ∀ j ∈ subtree, decode j = some target →
      decode w = decode j ∧ wins (price (cost w)) w (price (cost j)) j := by
  intro j hj correct
  obtain ⟨h, order⟩ := bound j hj
  have := admissible _ _ h
  refine ⟨valid.trans correct.symm, ?_⟩
  unfold wins at *
  omega

-- Unsigned mask loop subtracts 71 modulo 256 after shifting out
-- the end-of-word bit. Literal escape 64 ends a word, 65 continues.
theorem shortDigit (v stop : Nat) (lo : 0 < v) (hi : v < 128) (bit : stop < 2) :
    (2*v + stop)/2 ≠ 0 ∧ (2*v + stop) % 2 = stop ∧
    ((2*v + stop)/2 + 185) % 256 = (v + 185) % 256 := by omega

theorem escape (tag b : Nat) (h : tag = 64 ∨ tag = 65) (byte : b < 256) :
    (65-tag)/2 = 0 ∧ (65-tag)%2 = (if tag = 64 then 1 else 0) ∧
    ((b+71)%256 + 185)%256 = b := by split <;> omega

def pairs : List (Nat × Nat × Nat) :=
  [(496391, 13210, 13218),
   (496394, 13259, 13280),
   (496409, 13257, 13281),
   (496395, 13300, 13284),
   (496410, 13286, 13286),
   (496386, 13264, 13282),
   (496395, 13264, 13285),
   (496387, 13264, 13281),
   (496403, 13264, 13286),
   (496345, 13239, 13252),
   (496335, 13241, 13253),
   (496372, 13247, 13270),
   (496344, 13246, 13264),
   (496378, 13252, 13269),
   (496355, 13239, 13266),
   (496381, 13252, 13271),
   (496361, 13238, 13272),
   (496344, 13289, 13308),
   (496349, 13295, 13308),
   (496376, 13293, 13301),
   (496255, 13348, 13352)]

def menu := pairs.flatMap fun (m,a,b) =>
  [(a,18253),(b,18275)].flatMap fun (reader,pic) =>
    [1086,1080].map fun loader => price ⟨loader,reader,m,pic⟩

set_option maxRecDepth 8000 in
set_option maxHeartbeats 1000000 in
theorem minimum :
    menu.length = 84 ∧ menu[41]? = some 571259 ∧
    menu.all (fun x => decide (571259 ≤ x)) = true ∧
    (menu.take 41).all (fun x => decide (571259 < x)) = true := by
  decide +kernel

end BranchSearch
