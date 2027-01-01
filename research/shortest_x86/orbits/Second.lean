import OrbitGrid
namespace Second

inductive Policy where
  | shared | isolated | near | far
  deriving DecidableEq

def row (p : Policy) (file age : Nat) :=
  if file < 10 then 0 else match p with
  | .shared => 0
  | .isolated => age
  | .near => 3-age
  | .far => age-2

theorem unchanged (p : Policy) (file age : Nat) (h : file < 10) :
    row p file age = 0 := by simp [row,h]

theorem safe (p : Policy) (file h : Nat) :
    row p file (OrbitGrid.route 2 3 h) < 8 := by
  have e := OrbitGrid.safe 2 3 h (by decide)
  unfold row
  split
  · decide
  · cases p <;> simp <;> omega

theorem assignments (file : Nat) (h : 10 ≤ file) :
    [Policy.isolated,.near,.far].map (fun p => (row p file 2,row p file 3)) =
    [(2,3),(1,0),(0,1)] := by simp [row,Nat.not_lt.mpr h]

theorem breakEven (m p saving cost : Nat) :
    Orbits.price m (p+cost) < Orbits.price (m+saving) p ↔ cost < saving := by
  unfold Orbits.price
  omega

def keys := [Policy.shared,.isolated,.near,.far].flatMap fun p =>
  [true,false].flatMap fun c => [0,87].map fun k => (p,c,k)
