import Std

namespace MinArc.Books

-- The length field is included in the decoder. Restore canonical order.
theorem frame (a b : List UInt8) :
    (a ++ b).take a.length = a ∧ (a ++ b).drop a.length = b := by simp

theorem reversed (a b : List UInt8) :
    (b ++ a).drop b.length ++ (b ++ a).take b.length = a ++ b := by simp

theorem savings (s1 s2 r1 r2 s r : Int) :
    (s1+r1)+(s2+r2)-(s+r) = (s1+s2-s)+(r1+r2-r) := by omega

-- Scores are excess squared losses versus the same ensemble. Ties keep left.
theorem retain (x y : Int) :
    (if x ≤ y then x else y) ≤ x ∧ (if x ≤ y then x else y) ≤ y := by
  split <;> omega

abbrev Plan := List Int

def base : List Plan :=
  [0,1].flatMap (fun rev => [0,1,2].map fun mode => [rev,mode,252,2,27,0,0]) ++
  [[0,0,252,2,27,-1,0], [1,0,252,2,27,-1,0],
   [0,0,248,2,27,0,3], [1,0,248,2,27,0,3], [0,3,252,2,27,0,0]]

structure Price where
  packet : Nat
  reader : Nat
  builds : List Nat

def Price.total (r : Price) := r.packet + r.reader

def valid (r : Price) : Bool :=
  r.builds.length == 3 && r.packet > 0 && r.reader > 0 &&
    r.builds.contains r.total && r.builds.all (r.total ≤ ·)

def options (left right rs : List Price) :=
  ((left.flatMap Price.builds).flatMap fun x =>
    (right.flatMap Price.builds).map (x + ·)) ++ rs.flatMap Price.builds

def minimumCost (left right rs : List Price) (n : Nat) : Prop :=
  (left ++ right ++ rs).all valid = true ∧ n ∈ options left right rs ∧
    (options left right rs).all (n ≤ ·) = true

theorem lower (left right rs n) (h : minimumCost left right rs n) (m : Nat)
    (hm : m ∈ options left right rs) : n ≤ m :=
  of_decide_eq_true (List.all_eq_true.mp h.2.2 m hm)

def menu (rs : List Price) : List Plan :=
  let costs := rs.map Price.total
  let rev : Int := if costs[3]?.getD 0 < costs[0]?.getD 0 then 1 else 0
  base ++ (([248,252] : List Int).flatMap fun t =>
    ([1,2] : List Int).flatMap fun r =>
      ([27,32] : List Int).filterMap fun w =>
        if t == 252 && r == 2 && w == 27 then none
        else some [rev,0,t,r,w,0,0]) ++ [[1-rev,0,248,2,27,0,0]] ++
    ([248,252] : List Int).flatMap fun t =>
      ([1,2] : List Int).flatMap fun r =>
        ([27,32] : List Int).filterMap fun w =>
          if r == 2 && w == 27 then none else some [1-rev,0,t,r,w,0,0]

end MinArc.Books
