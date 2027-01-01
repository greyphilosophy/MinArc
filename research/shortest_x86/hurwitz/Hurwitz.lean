import Std
namespace Hurwitz

abbrev Rank := Fin 8
abbrev Profile := Fin 4
def mass (p : Profile) (r : Rank) : Nat :=
  4096 / (r.val + (if p.val % 2 = 0 then 1 else 4)) ^ (1 + p.val / 2)

def total (p : Profile) := ((List.finRange 8).map (mass p)).sum

theorem normalized : ∀ p : Profile, ∀ r : Rank,
    0 < mass p r ∧ mass p r < total p := by decide +kernel

def wordVote (p : Profile) (r : Rank) := 16 * mass p r / total p
def distanceVote (p : Profile) (r : Rank) := 1 + 64 * mass p r / total p
def tail (p : Profile) (r : Rank) :=
  (((List.finRange 8).filter (fun j => r ≤ j)).map (mass p)).sum
def runVote (p : Profile) (r : Rank) :=
  16 * (tail p r - mass p r) / tail p r

theorem boundedVotes : ∀ p : Profile, ∀ r : Rank,
    wordVote p r ≤ 16 ∧ distanceVote p r ≤ 65 ∧
    mass p r ≤ tail p r ∧ runVote p r < 16 := by decide +kernel

def signedWeight (r : Rank) : Int :=
  if r.val % 2 = 0 then Int.ofNat (r.val / 2) else -1 - Int.ofNat (r.val / 2)
def zigzag (x : Int) : Nat := if x < 0 then 2*x.natAbs-1 else 2*x.natAbs
theorem recover : ∀ r : Rank, zigzag (signedWeight r) = r.val := by decide +kernel

def branch (p : Profile) (node : Nat) :=
  (((List.finRange 8).filter (fun r =>
    let x := 8+r.val
    x = node || x/2 = node || x/4 = node || x/8 = node)).map (mass p)).sum
theorem weightSplit : ∀ p : Profile, ∀ n : Fin 8, n.val > 0 →
    branch p n = branch p (2*n.val) + branch p (2*n.val+1) := by decide +kernel

-- A score update followed by periodic common discounting.
def update (old cost : Profile → Nat) (halve : Bool) (p : Profile) :=
  (old p + cost p) / (if halve then 2 else 1)
theorem discountPreserves (old cost : Profile → Nat) (p q : Profile)
    (h : old p + cost p ≤ old q + cost q) (b : Bool) :
    update old cost b p ≤ update old cost b q :=
  by cases b <;> simp only [update, Bool.false_eq_true, ↓reduceIte] <;> omega

-- The scheduler pays the rank cost plus the uniform within-shell cost.
def programCost (cost : Rank → Nat) (radius : Fin 5) :=
  cost ⟨radius.val, by omega⟩ + [0,512,662,512,0][radius.val]!
theorem programOrder (cost : Rank → Nat) (a b : Fin 5)
    (h : programCost cost a ≤ programCost cost b) (base : Nat) :
    base + programCost cost a ≤ base + programCost cost b :=
  Nat.add_le_add_left h base

def complete (xs : List Nat) := xs.mergeSort = List.range 16
theorem coverage (xs : List Nat) (h : complete xs) (m : Fin 16) :
    m.val ∈ xs := by
  unfold complete at h
  have hmem : m.val ∈ xs.mergeSort (· ≤ ·) := by
    rw [h]
    exact List.mem_range.mpr m.isLt
  exact List.mem_mergeSort.mp hmem

end Hurwitz

namespace Hurwitz
def prices : List (Nat × Nat) := [(562,1165576), (1376,1135850), (1376,1136612), (1536,1112982), (1312,1175885), (1568,1143800), (1504,1145321), (1696,1120531), (1344,1163997), (1568,1135412), (1568,1135476), (1824,1112705), (1504,1174606), (1792,1143402), (1760,1144429), (1952,1120275)]
def cost (m : Fin 16) : Nat :=
  let p := prices[m.val]!
  p.1 + p.2

theorem measuredMinimum : prices.length = 16 ∧
    cost 3 = 1114518 ∧
    ∀ m : Fin 16, cost 3 ≤ cost m := by decide +kernel
end Hurwitz
