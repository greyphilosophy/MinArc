import Hurwitz

namespace Hurwitz

-- The integer comparison below is exactly the half-tick error bound
-- |loss - 256 log2(total/mass)| < 1/2. No floating-point logarithm.
def losses : List (List Nat) :=
  [[369, 625, 775, 881, 964, 1031, 1088, 1137], [575, 658, 725, 782, 831, 875, 914, 949], [156, 668, 968, 1180, 1347, 1482, 1596, 1692], [422, 588, 724, 838, 934, 1025, 1107, 1178]]

def loss (p : Profile) (r : Rank) := losses[p.val]![r.val]!

def rounded (den num ticks : Nat) : Prop :=
  2^(2*ticks) * num^512 < 2 * den^512 ∧ den^512 < 2^(2*ticks+1) * num^512
instance (d n k : Nat) : Decidable (rounded d n k) := by unfold rounded; infer_instance

theorem shannon : ∀ p : Profile, ∀ r : Rank,
    rounded (total p) (mass p r) (loss p r) ∧ loss p r ≤ 1692 := by decide +kernel

theorem shellCost : ∀ i : Fin 5,
    rounded [1,4,6,4,1][i.val]! 1 [0,512,662,512,0][i.val]! := by decide +kernel

abbrev Scores := Profile → Nat
def prefer (s : Scores) (a b : Profile) := if s b < s a then b else a
def select (s : Scores) := prefer s (prefer s (prefer s 0 1) 2) 3

theorem pairMin (s : Scores) (a b : Profile) :
    s (prefer s a b) ≤ s a ∧ s (prefer s a b) ≤ s b := by
  unfold prefer
  split <;> omega

theorem optimal (s : Scores) (p : Profile) : s (select s) ≤ s p := by
  have cases4 : ∀ q : Profile, q = 0 ∨ q = 1 ∨ q = 2 ∨ q = 3 := by decide
  have h := pairMin s 0 1
  have j := pairMin s (prefer s 0 1) 2
  have k := pairMin s (prefer s (prefer s 0 1) 2) 3
  unfold select
  rcases cases4 p with rfl | rfl | rfl | rfl <;> omega

structure Fit where
  score : Scores
  best : Profile
  age : Fin 256

def observe (f : Fit) (r : Rank) : Fit :=
  let fees := fun p => loss p r
  let next := fun p => f.score p + fees p
  ⟨update f.score fees (f.age.val == 255), select next,
   ⟨(f.age.val+1)%256, Nat.mod_lt _ (by decide)⟩⟩

-- The C reader chooses BEFORE halving. Ties introduced by rounding
-- need not preserve the lowest index, but still preserve optimality.
theorem chosen (f : Fit) (r : Rank) (p : Profile) :
    (observe f r).score (observe f r).best ≤ (observe f r).score p :=
  discountPreserves f.score (fun q => loss q r) _ p
    (optimal (fun q => f.score q + loss q r) p) _

def safe (f : Fit) := ∀ p, f.score p ≤ (256 + f.age.val) * 1692

theorem safeStep (f : Fit) (r : Rank) (h : safe f) : safe (observe f r) := by
  intro p
  have old := h p
  have fee := (shannon p r).2
  simp only [observe, update, beq_iff_eq]
  split <;> omega

-- Compare signed deltas to avoid truncation when either component grows.
theorem breakEven (baseReader basePayload reader payload : Nat) :
    reader + payload < baseReader + basePayload ↔
    (reader : Int) - baseReader < (basePayload : Int) - payload := by omega

theorem measuredDeltas : cost 3 + 51620 = cost 0 ∧ cost 11 = cost 3 + 11 ∧
    1824 - 1536 = 288 ∧ 1112982 - 1112705 = 277 := by decide +kernel

-- Replay the adaptive scheduler, including strict improvements and mask ties.
abbrev Mask := Fin 16
def radius (a b : Mask) : Fin 5 :=
  let d := a.val ^^^ b.val
  ⟨d%2 + d/2%2 + d/4%2 + d/8%2, by omega⟩

structure Plan where
  best : Mask
  scores : Scores
  seen : List Mask

def addProgram (s : Plan) (m : Mask) : Plan :=
  if cost m < cost s.best then
    ⟨m, fun p => s.scores p + loss p ⟨(radius m s.best).val, by omega⟩, m :: s.seen⟩
  else {s with seen := m :: s.seen}

def key (s : Plan) (m : Mask) :=
  16 * programCost (loss (select s.scores)) (radius m s.best) + m.val

def validOrder (s : Plan) : List Mask → Bool
  | [] => true
  | m :: ms => !s.seen.contains m &&
      (List.finRange 16).all (fun n => s.seen.contains n || key s m ≤ key s n) &&
      validOrder (addProgram s m) ms

def order : List Mask := [0, 15, 7, 11, 4, 3, 12, 1, 2, 8, 13, 14, 5, 6, 9, 10]
theorem scheduled : order.head? = some 0 ∧
    validOrder ⟨0, fun _ => 0, [0]⟩ order.tail = true ∧
    (order.map Fin.val).mergeSort = List.range 16 := by decide +kernel

end Hurwitz
