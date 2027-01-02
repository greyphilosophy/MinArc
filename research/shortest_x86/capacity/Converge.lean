import Std

namespace MinArc.Converge

abbrev Plan := List Nat
def probes : List Plan := [[32,2,10,17],[8,3,6,15],[24,6,12,19],[48,1,8,16]]

def valid (p : List Int) : Bool :=
  match p with
  | [a,b,s,t] => decide (1 ≤ b ∧ b ≤ 16 ∧ b < a ∧ a ≤ 64 ∧
      0 ≤ s ∧ s ≤ 16 ∧ 1 ≤ t ∧ t ≤ 29)
  | _ => false

-- Signed offsets before domain filtering prevent boundary saturation.
def poll (p : Plan) (radius : Nat) : List Plan :=
  match p.map Int.ofNat with
  | [a,b,s,t] =>
    let r : Int := radius
    let h := min r 2
    let ps := [[a-r,b,s,t],[a+r,b,s,t],[a,b-h,s,t],[a,b+h,s,t],
               [a,b,s-h,t],[a,b,s+h,t],[a,b,s,t-1],[a,b,s,t+1],
               [a+r,b-h,s+h,t],[a-r,b+h,s-h,t]]
    (ps.filter valid).map (List.map Int.toNat)
  | _ => []

def batch (p : Plan) (r k : Nat) := poll p r ++ probes[k]?.toList

-- left includes this round's probe, if any.
def next (r left old new : Nat) :=
  if new < old then min 8 (2*r)
  else if r > 1 then r/2
  else if left ≤ 1 then 0 else 1

def rank (price left r : Nat) := 45*price + 9*left + r

theorem progress (r left old new : Nat) (hr : 1 ≤ r ∧ r ≤ 8)
    (hl : left ≤ 4) (hn : new ≤ old) :
    rank new (left-1) (next r left old new) < rank old left r := by
  unfold rank next
  repeat' first | omega | split

theorem stop (r left old new : Nat) (hr : 1 ≤ r) (hn : new ≤ old) :
    next r left old new = 0 ↔ r = 1 ∧ left ≤ 1 ∧ new = old := by
  unfold next
  repeat' first | omega | split

def localMin (p : Plan) (cost : Plan → Nat) :=
  ∀ q ∈ poll p 1, cost p ≤ cost q

theorem converged (p : Plan) (cost : Plan → Nat) (r k new : Nat)
    (hr : 1 ≤ r) (hn : new ≤ cost p)
    (least : ∀ q ∈ batch p r k, new ≤ cost q)
    (halt : next r (4-k) (cost p) new = 0) :
    localMin p cost ∧ 4 ≤ k+1 := by
  obtain ⟨e,h,f⟩ := (stop _ _ _ _ hr hn).mp halt
  subst r
  subst new
  exact ⟨fun q hq => least q (List.mem_append_left _ hq), by omega⟩

end MinArc.Converge

namespace MinArc.Converge

structure Round where
  before : Nat
  radius : Nat
  tested : List Nat
  afterIndex : Nat

-- Trace indices refer to one shared table of measured plans and prices.
def check (ps : List Plan) (prices : List Nat) (winner k i r : Nat) : List Round → Bool
  | [] => r == 0 && i == winner
  | s::ss =>
    let atPlan := fun j : Nat => ps[j]?.getD []
    let price := fun j : Nat => prices[j]?.getD 0
    let j := s.afterIndex
    let candidates := i :: s.tested
    r != 0 && s.before == i && s.radius == r &&
      s.tested.map atPlan == batch (atPlan i) r k &&
      candidates.contains j && candidates.all (fun u => decide (price j ≤ price u)) &&
      (j == i || decide (price j < price i)) &&
      check ps prices winner (k+1) j (next r (4-k) (price i) (price j)) ss

end MinArc.Converge
