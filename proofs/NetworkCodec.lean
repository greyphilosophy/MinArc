import proofs.NetworkGrowth
import proofs.Improve

/-!
An executable reference language, with the interpreter shared. The network,
edits, gate, residuals, and terminator are charged. No arithmetic coder or
compiler correctness is assumed. Prices in this module are bits.
-/
namespace MinArc.Network.Packet
open Code Witness Improve

-- A perfect eight-bit run costs two bits. Other bits use a literal
-- residual preceded by a one. The terminator is 01.
def pack : List Bool → List Bool
  | [] => [false,true]
  | false::false::false::false::false::false::false::false::xs => false::false::pack xs
  | b::xs => true::b::pack xs

def unpackBits : List Bool → Option (List Bool)
  | [false,true] => some []
  | false::false::xs => (unpackBits xs).map (List.replicate 8 false ++ ·)
  | true::b::xs => (unpackBits xs).map (b :: ·)
  | _ => none

theorem packRound (xs : List Bool) : unpackBits (pack xs) = some xs := by
  induction xs using pack.induct <;> rw [pack] <;> simp_all [unpackBits, List.replicate_succ]

def residual (p : Plan) (s : Live) : List Bool → List Bool
  | [] => []
  | y :: ys => (y ^^ guess s) :: residual p (learn p s y) ys

def recover (p : Plan) (s : Live) : List Bool → List Bool
  | [] => []
  | e :: es =>
    let y := e ^^ guess s
    y :: recover p (learn p s y) es

theorem synchronized (p : Plan) (s : Live) (ys : List Bool) :
    recover p s (residual p s ys) = ys := by
  induction ys generalizing s with
  | nil => rfl
  | cons y ys ih => simp [recover, residual, ih]

def parseTree : Nat → List Bool → Option (Tree × List Bool)
  | 0, _ => none
  | _+1, [] => none
  | _+1, false :: bs => some (.z,bs)
  | k+1, true :: bs => do
    let (a,as') ← parseTree k bs
    let (b,bs') ← parseTree k as'
    return (.node a b, bs')

theorem readPrefix (t : Tree) (tail : List Bool) (fuel : Nat)
    (h : (bits t).length ≤ fuel) :
    parseTree fuel (bits t ++ tail) = some (t,tail) := by
  induction t generalizing tail fuel with
  | z => cases fuel <;> simp_all [bits, parseTree]
  | node a b ha hb =>
    simp [bits] at h
    cases fuel with
    | zero => omega
    | succ k =>
      simp [bits, parseTree, List.append_assoc, ha _ k (by omega), hb _ k (by omega)]

def emit (p : Plan) (ys : List Bool) :=
  bits (planTree p) ++ pack (residual p (start p) ys)

def read (bs : List Bool) : Option (List Bool) := do
  let (t,tail) ← parseTree bs.length bs
  let p := readPlan t
  let es ← unpackBits tail
  return recover p (start p) es

theorem roundTrip (p : Plan) (ys : List Bool) : read (emit p ys) = some ys := by
  unfold read emit
  rw [readPrefix _ _ _ (by simp)]
  simp [packRound, synchronized]

def language : Language (List Bool) (List Bool) := ⟨read, List.length⟩
def candidate (ys : List Bool) (p : Plan) : Candidate language ys :=
  ⟨emit p ys, roundTrip p ys⟩

theorem profitable (ys : List Bool) (a b : Plan) :
    price (candidate ys b) < price (candidate ys a) ↔
    (bits (planTree b)).length + (pack (residual b (start b) ys)).length <
    (bits (planTree a)).length + (pack (residual a (start a) ys)).length := by
  simp [price, candidate, language, emit]

-- Enumerate plans, including the code to generate future changes.
def decodePlan (bs : List Bool) : Option Plan :=
  let p := readPlan ((bs.foldr push []).headD .z)
  if bits (planTree p) = bs then some p else none

def plans (k : Nat) := (strings k).filterMap decodePlan

theorem coverage (p : Plan) (k : Nat) :
    p ∈ plans k ↔ (bits (planTree p)).length ≤ k := by
  rw [plans, List.mem_filterMap]
  constructor
  · rintro ⟨bs, h, d⟩
    unfold decodePlan at d
    dsimp only at d
    split at d
    · rename_i eq
      rw [← Option.some.inj d, eq]
      exact (bounded _ _).mp h
    · contradiction
  · intro h
    exact ⟨_, (bounded _ _).mpr h, by simp [decodePlan, parse]⟩

def optimize (ys : List Bool) (base : Plan) (k : Nat) :=
  choose (candidate ys base) ((plans k).map (candidate ys))

theorem minimum (ys : List Bool) (base p : Plan) (k : Nat)
    (fits : (bits (planTree p)).length ≤ k) :
    price (optimize ys base k) ≤ price (candidate ys p) :=
  (cheapest _ _).2 _ (List.mem_map.mpr ⟨p, (coverage p k).mpr fits, rfl⟩)

-- The incumbent itself supplies a finite completeness cutoff: a larger
-- architecture cannot pay for its own prefix even with free residuals.
theorem allPlans (ys : List Bool) (base p : Plan) :
    price (optimize ys base (price (candidate ys base))) ≤ price (candidate ys p) := by
  by_cases h : (bits (planTree p)).length ≤ price (candidate ys base)
  · exact minimum _ _ _ _ h
  · have lower : (bits (planTree p)).length ≤ price (candidate ys p) := by
      simp [price, candidate, language, emit]
    exact Nat.le_trans (cheapest _ _).1 (Nat.le_trans (Nat.le_of_not_ge h) lower)

end MinArc.Network.Packet
