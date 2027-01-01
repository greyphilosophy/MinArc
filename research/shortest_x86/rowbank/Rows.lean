import Learning
namespace RowBank

def slots (a d : Nat) := (List.range 7).map (fun j => a + d*j)
def allowed : List (Nat × Nat) := [(0,2),(1,2),(9,1)]

theorem synthesized : ∀ p ∈ allowed,
    (slots p.1 p.2).length = 7 ∧ (slots p.1 p.2).Nodup ∧
    ∀ i ∈ slots p.1 p.2, i < 16 := by decide +kernel

theorem partition (k i : Nat) (hk : k < 20) (hi : i < 16) :
    k < 20+i ∧ 20+i < 36 := by omega

def score (w x : Nat → Int) (is : List Nat) :=
  (is.map (fun i => w i * x i)).sum

theorem appendScore (w x : Nat → Int) (is js : List Nat) :
    score w x (is ++ js) = score w x is + score w x js := by
  unfold score
  induction is with
  | nil => simp
  | cons i is ih => simp only [List.cons_append,List.map_cons,List.sum_cons,ih,Int.add_assoc]

theorem sharedUpdate (w e h : Int) (xs : List Int) :
    (xs.map (fun x => (w + e*h)*x)).sum =
    (xs.map (fun x => w*x)).sum + (xs.map (fun x => e*h*x)).sum := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.map_cons,List.sum_cons,ih]
    rw [Int.add_mul]
    omega

end RowBank
