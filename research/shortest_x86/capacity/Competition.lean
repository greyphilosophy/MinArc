import Std

namespace MinArc.Competition

inductive Policy where
  | fast | slow | reversal | damped

-- Late output rate in 512ths. None denotes a previously unseen tree node.
def rate (k : Policy) (s : Nat) (prev : Option Bool) (y middle : Bool) : Nat :=
  match k with
  | .fast => 8+s
  | .slow => 8-s
  | .reversal => match prev with
    | none => 8
    | some b => if b = y then 8-s else 8+s
  | .damped => if middle then 8-s else 8

theorem bounded (k s prev y middle) (ok : s ≤ 8) :
    rate k s prev y middle ≤ 16 := by
  cases k <;> cases prev <;> simp [rate] <;> (try split) <;> omega

theorem balanced (s prev y middle) (ok : s ≤ 8) :
    rate .fast s prev y middle + rate .slow s prev y middle = 16 := by
  simp [rate]
  omega

theorem reverses (s b middle) :
    rate .reversal s (some b) (!b) middle = 8+s := by
  cases b <;> simp [rate]

-- Exact scaled arithmetic. The implementation uses floats and clips the
-- discounted score; the identity describes its pre-rounding increment.
def advantage (y v q : Int) := (v-q)*(2*y-q-v)
theorem scoreDiff (y v q : Int) :
    advantage y v q = (y-q)*(y-q) - (y-v)*(y-v) := by
  unfold advantage
  rw [show 2*y = y+y by omega]
  simp only [Int.mul_add, Int.sub_mul, Int.mul_sub, Int.mul_comm v y,
    Int.mul_comm q y, Int.mul_comm v q, Int.mul_left_comm, Int.mul_assoc]
  omega

abbrev Plan := Nat × Nat × Bool

def menu : List Plan :=
  [(60,0,false)] ++
  [1,2,3,4].flatMap (fun s => [(60,s,false),(60,s,true)]) ++
  [59,61,62,63].flatMap (fun t => [(t,0,false),(t,3,true)]) ++
  [5,6,7,8].map (fun s => (60,s,true)) ++
  [1,2,4,5,6,7,8].map (fun s => (63,s,true))

structure Row where
  plan : Plan
  packet : Nat
  reader : Nat
  sizes : List Nat

def valid (r : Row) : Bool :=
  r.sizes.length == 3 && r.packet > 0 && r.reader > 0 &&
  r.sizes.contains (r.packet+r.reader) &&
  r.sizes.all (fun n => decide (r.packet+r.reader ≤ n))

def certifiedFor (expected : List Plan) (rs : List Row) (winner : Row) : Prop :=
  rs.map Row.plan = expected ∧ rs.all valid = true ∧
  (winner.packet + winner.reader, winner.plan) ∈
    rs.map (fun r => (r.packet+r.reader,r.plan)) ∧
  rs.all (fun r => r.sizes.all fun n => decide (winner.packet+winner.reader ≤ n)) = true

abbrev certified := certifiedFor menu

theorem minimum (expected rs w) (h : certifiedFor expected rs w) (r : Row) (hr : r ∈ rs)
    (n : Nat) (hn : n ∈ r.sizes) : w.packet + w.reader ≤ n := by
  exact of_decide_eq_true (List.all_eq_true.mp (List.all_eq_true.mp h.2.2.2 r hr) n hn)

end MinArc.Competition
