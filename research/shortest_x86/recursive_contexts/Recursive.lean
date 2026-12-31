
-- A rule receives the outcome only when updating after a prediction.
inductive Rate where
  | fixed (eighths : Fin 11)
  | discount (onCorrect : Bool)
def scale (rule : Rate) (correct : Bool) : Nat :=
  match rule with
  | .fixed n => n.val
  | .discount c => if c == correct then 6 else 8
def admitted : List Rate :=
  [.fixed 8,.fixed 6,.fixed 7,.fixed 9,.fixed 10,.discount true,.discount false]
theorem rangeScale (r : Rate) (hr : r ∈ admitted) (c : Bool) :
    6 ≤ scale r c ∧ scale r c ≤ 10 := by
  simp [admitted] at hr
  rcases hr with h|h|h|h|h|h|h <;> subst r <;> cases c <;> decide

structure Policy where
  distance : Nat
  split : Nat
  rule : Rate
def bank (p : Policy) (h : Nat) :=
  15872 + (h / 2^p.distance % 2^(9-p.split))*2^p.split + h % 2^p.split
theorem inBank (p : Policy) (h : Nat) (hs : p.split ≤ 9) :
    15872 ≤ bank p h ∧ bank p h < 16384 := by
  have a := Nat.mod_lt (h / 2^p.distance) (Nat.two_pow_pos (9-p.split))
  have b := Nat.mod_lt h (Nat.two_pow_pos p.split)
  have e : 2^(9-p.split) * 2^p.split = 512 := by
    rw [← Nat.pow_add, Nat.sub_add_cancel hs]
  have bound := Nat.mul_le_mul_right (2^p.split) a
  rw [Nat.succ_mul, e] at bound
  unfold bank
  omega

def revisions : Shtuka.Engine (List Policy) Policy where
  pack := List.cons
  unpack := fun _ s => s.tail
  inverse := by intros; rfl
theorem switchPolicy (x stem old fresh : List Policy) :
    Shtuka.build revisions (Shtuka.undo revisions old (Shtuka.build revisions x (stem ++ old))) fresh =
      Shtuka.build revisions x (stem ++ fresh) :=
  Shtuka.rebranch revisions x stem old fresh
def descend (next : Policy → Policy) : Nat → Policy → List Policy
  | 0, p => [p]
  | n+1,p => p :: descend next n (next p)
theorem depth (next : Policy → Policy) (fuel : Nat) (p : Policy) :
    (descend next fuel p).length = fuel+1 := by
  induction fuel generalizing p with
  | zero => rfl
  | succ n ih => simp [descend, ih]
