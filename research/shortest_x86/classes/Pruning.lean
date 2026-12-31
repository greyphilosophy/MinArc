import Intermediate

namespace Pruning

-- At each node the next saving can be skipped or taken. The original
-- exhaustive order puts the cheaper child second.
def leaves (cost start : Nat) : List Nat → List (Nat × Nat)
  | [] => [(cost, start)]
  | s :: ss => leaves cost start ss ++
      leaves (cost - s) (start + 2 ^ ss.length) ss

theorem bound (ss : List Nat) (cost start p i : Nat)
    (h : (p,i) ∈ leaves cost start ss) :
    cost - ss.sum ≤ p ∧ start ≤ i := by
  induction ss generalizing cost start with
  | nil =>
    simp [leaves] at h
    simp [h]
  | cons s ss ih =>
    simp only [leaves, List.mem_append] at h
    rw [List.sum_cons]
    rcases h with h | h
    · have := ih cost start h
      omega
    · have := ih (cost - s) (start + 2 ^ ss.length) h
      have hn : 0 ≤ 2 ^ ss.length := Nat.zero_le _
      omega

def wins (a i b j : Nat) := a < b ∨ (a = b ∧ i ≤ j)

-- The incumbent is a completed leaf. A lower bound alone cannot serve
-- as an incumbent. Preserve the first exhaustive ID even on equal prices.
theorem prune (a b : Intermediate.Path)
    (eq : Intermediate.observe a = Intermediate.observe b)
    (decode : (List (Nat × Bool) × List UInt8 × List UInt8 × List UInt8) → List UInt8)
    (ss : List Nat) (cost start price id p i : Nat)
    (cut : wins price id (cost - ss.sum) start)
    (child : (p,i) ∈ leaves cost start ss) :
    decode (Intermediate.observe a) = decode (Intermediate.observe b) ∧
    wins price id p i := by
  refine ⟨congrArg decode eq, ?_⟩
  have := bound ss cost start p i child
  unfold wins at *
  omega

def plan := Intermediate.plan ++ [(1,1089+13208+496410+4573+37781+18271,0)]

def enumerate : List (Nat × Nat × Nat) → Nat → List (Nat × Nat × Nat)
  | [], _ => []
  | (k,n,z) :: xs, start =>
    let credits := if z = 0 then [1,1,1] else [z,1,1,1]
    (leaves n start credits).map (fun r => (k,r)) ++
      enumerate xs (start + 2 ^ credits.length)

def menu := enumerate plan 0
def kept : List (Nat × Nat × Nat) := [(0,571513,47),(1,571329,79)]

set_option maxRecDepth 8000 in
set_option maxHeartbeats 1000000 in
theorem ledger :
    menu.length = 80 ∧
    kept.all (fun r => menu.contains r) = true ∧
    menu.all (fun x => kept.any fun r =>
      x.1 == r.1 && (decide (r.2.1 < x.2.1) ||
        (r.2.1 == x.2.1 && decide (r.2.2 ≤ x.2.2)))) = true ∧
    menu.contains (1,571329,79) = true ∧
    menu.all (fun x => decide (571329 ≤ x.2.1)) = true := by
  decide +kernel

end Pruning
