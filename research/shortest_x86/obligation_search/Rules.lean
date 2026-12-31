import Machine

namespace TinyProof

-- Observing the second and third outputs differ rules out any MOV in a
-- producing cycle. Every remaining update moves by one on a byte circle.
def shift (b : Block) : Option Int :=
  match b with
  | [] => some 0
  | .put::xs => shift xs
  | .mov _::_ => none
  | .inc::xs => (shift xs).map (· + 1)
  | .dec::xs => (shift xs).map (· - 1)

theorem action (b : Block) :
    match shift b with
    | none => ∃ v, ∀ a, next b a = v
    | some d =>
      (∀ a, (next b a : Int) % 256 = ((a:Int)+d)%256) ∧
      2*d ≤ (size b:Int) - writes b ∧ -2*d ≤ (size b:Int) - writes b ∧
      d ≤ (b.length:Int) - writes b ∧ -d ≤ (b.length:Int) - writes b := by
  induction b with
  | nil => simp [shift,next,size,writes]
  | cons o b ih =>
    have eq (a : Nat) : next (o::b) a = next b (step a o) := rfl
    have cost : size (o::b) = (bytes o).length + size b := by simp [size]
    rw [cost]
    cases o with
    | mov v => exact ⟨next b v.toNat,fun _ => rfl⟩
    | put =>
      cases s : shift b <;> simp only [shift,s] at ih ⊢
      · exact ih
      · simp only [bytes,writes,List.length_cons,List.length_nil]
        exact ⟨ih.1,by omega,by omega,by omega,by omega⟩
    | inc | dec =>
      cases s : shift b <;> simp only [shift,s,Option.map] at ih ⊢
      · obtain ⟨v,h⟩ := ih
        exact ⟨v,fun a => by rw [eq,h]⟩
      · simp only [bytes,writes,List.length_cons,List.length_nil]
        refine ⟨?_,by omega,by omega,by omega,by omega⟩
        intro a
        rw [eq,ih.1]
        simp only [step]
        omega

theorem observeShift (b : Block) (x y : Nat) (d : Int)
    (h : (y:Int)%256 = ((x:Int)+d)%256) (free : shift b ≠ none) :
    (first b y : Int)%256 = ((first b x : Int)+d)%256 := by
  induction b generalizing x y with
  | nil => exact h
  | cons op b ih =>
    cases op with
    | put => exact h
    | mov v => simp [shift] at free
    | inc | dec =>
      simp only [first,step]
      apply ih
      · omega
      · intro e
        simp [shift,e] at free

def jump (x y : Nat) : Nat := min ((y+256-x)%256) ((x+256-y)%256)

theorem distance (x y : Nat) (d : Int) (_hx : x < 256) (_hy : y < 256)
    (h : (y:Int)%256 = ((x:Int)+d)%256) : (jump x y : Int) ≤ d ∨ (jump x y : Int) ≤ -d := by
  unfold jump
  omega

-- A failed prediction of a constant suffix turns into a cost and fuel bound.
theorem movement (b : Block) (a n x y : Nat)
    (one : writes b = 1) (hx : x < 256) (hy : y < 256) (different : x ≠ y)
    (p : (iterations b n a)[1]? = some x) (q : (iterations b n a)[2]? = some y) :
    1+2*jump x y ≤ size b ∧ 1+jump x y ≤ b.length := by
  cases n with
  | zero => simp [iterations] at p
  | succ n =>
    cases n with
    | zero => simp [iterations,sole b _ one] at p
    | succ n =>
      cases n with
      | zero => simp [iterations,sole b _ one] at q
      | succ n =>
        simp [iterations,sole b _ one] at p q
        have act := action b
        cases s : shift b with
        | none =>
          rw [s] at act
          obtain ⟨v,h⟩ := act
          simp only [h] at p q
          exact (different (p.symm.trans q)).elim
        | some d =>
          simp only [s] at act
          have e := observeShift b _ _ d (act.1 (next b a)) (by simp [s])
          rw [p,q] at e
          have m := distance _ _ _ hx hy e
          omega

theorem movementFloor (xs : List Nat) (fuel cost x y : Nat)
    (space : xs.length+2 ≤ fuel) (bounded : fuel < modulus)
    (hx : x < 256) (hy : y < 256) (different : x ≠ y)
    (p : xs[1]? = some x) (q : xs[2]? = some y) (run : Run xs fuel cost) :
    xs.length+3 ≤ cost ∨
    (4+2*jump x y ≤ cost ∧ 1+2*jump x y ≤ 126 ∧ xs.length*(2+jump x y)+1 ≤ fuel) := by
  have hn : xs.length < modulus := by omega
  cases run with
  | literal _ => exact .inl (by omega)
  | many _ t u ht later tm e f =>
    exact (noSecond _ t u hn ht later (by omega) e f).elim
  | flat b out tm =>
    left
    have len := count b 0
    rw [out] at len
    apply Nat.le_of_not_gt
    intro small
    have zeros := (blockCost b).2 (by omega) 0
    rw [out] at zeros
    exact different ((zeros x (List.mem_of_getElem? p)).trans
      (zeros y (List.mem_of_getElem? q)).symm)
  | loop pre b post al t disp positive time exit out =>
    have tmin := Nat.mul_le_mul_left t (show 1 ≤ b.length+1 by omega)
    rw [Nat.mul_one] at tmin
    have eq := fall _ t hn positive (by omega) exit
    subst t
    have len := congrArg List.length out
    simp only [List.length_append, count, iterLength] at len
    rcases partition _ _ _ _ positive len with empty | active
    · have cp := (blockCost pre).1
      have cs := (blockCost post).1
      left; omega
    · have left : output pre 0 = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.1])
      have right : output post al = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.2])
      rw [left,right,List.nil_append,List.append_nil] at out
      rw [← out] at p q
      have m := movement _ _ _ _ _ active.1 hx hy different p q
      have l := Nat.mul_le_mul_left xs.length (show 2+jump x y ≤ b.length+1 by omega)
      right; omega

end TinyProof
