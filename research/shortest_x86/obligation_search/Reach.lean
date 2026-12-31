import Rules

namespace TinyProof

-- Supply semantic constraints, leaving the choice of guard and objective
-- coefficients to the conjecture generator.
theorem prefixSteps (b : Block) (a : Nat) (free : shift b ≠ none) :
    ∃ d : Int, (first b a : Int)%256 = ((a:Int)+d)%256 ∧
      2*d ≤ (size b:Int) - writes b ∧ -2*d ≤ (size b:Int) - writes b := by
  induction b generalizing a with
  | nil => exact ⟨0, by simp [first], by simp [size,writes], by simp [size,writes]⟩
  | cons op b ih =>
    have cost : size (op::b) = (bytes op).length + size b := by simp [size]
    rw [cost]
    cases op with
    | put =>
      have h := (blockCost b).1
      simp only [first,bytes,List.length_cons,List.length_nil,writes]
      exact ⟨0,by simp,by omega,by omega⟩
    | mov v => simp [shift] at free
    | inc =>
      have h : shift b ≠ none := by intro e; simp [shift,e] at free
      simp only [first,step,bytes,List.length_cons,List.length_nil,writes]
      · obtain ⟨d,e,l,u⟩ := ih ((a+1)%256) h
        exact ⟨d+1,by omega,by omega,by omega⟩
    | dec =>
      have h : shift b ≠ none := by intro e; simp [shift,e] at free
      simp only [first,step,bytes,List.length_cons,List.length_nil,writes]
      · obtain ⟨d,e,l,u⟩ := ih ((a+255)%256) h
        exact ⟨d-1,by omega,by omega,by omega⟩

theorem reach (b pre : Block) (n z x y : Nat)
    (one : writes b = 1) (hz : z < 256) (different : x ≠ y)
    (r : (iterations b n (next pre 0))[0]? = some z)
    (p : (iterations b n (next pre 0))[1]? = some x)
    (q : (iterations b n (next pre 0))[2]? = some y) :
    2 ≤ size pre ∨ 1+2*jump 0 z ≤ size b := by
  by_cases hp : 2 ≤ size pre
  · exact .inl hp
  right
  rw [shortNext pre 0 (by omega)] at r p q
  match n with
  | 0 | 1 | 2 => simp [iterations,sole b _ one] at q
  | n+3 =>
    simp [iterations,sole b _ one] at p q r
    have free : shift b ≠ none := by
      intro e
      have a := action b
      rw [e] at a
      obtain ⟨v,h⟩ := a
      simp only [h] at p q
      exact different (p.symm.trans q)
    obtain ⟨d,e,l,u⟩ := prefixSteps b 0 free
    rw [r] at e
    have m := distance 0 z d (by decide) hz e
    omega

theorem encodingLength (b : Block) : size b + writes b = 2*b.length := by
  induction b with
  | nil => rfl
  | cons op b ih =>
    have cost : size (op::b) = (bytes op).length + size b := by simp [size]
    rw [cost]
    cases op <;> simp only [List.length_cons,bytes,List.length_nil,writes] <;> omega

-- Reflect the displacement before the first store. Its absolute value
-- after reflection still cannot exceed the number of AL updates.
theorem reflected (b : Block) (a : Nat) (d : Int) (s : shift b = some d) :
    ∃ k : Int, (first b a : Int)%256 = ((a:Int)+k)%256 ∧
      d-2*k ≤ (b.length:Int)-writes b ∧ 2*k-d ≤ (b.length:Int)-writes b := by
  induction b generalizing a d with
  | nil =>
    simp [shift] at s
    subst d
    exact ⟨0,by simp [first],by simp [writes],by simp [writes]⟩
  | cons o b ih =>
    cases o with
    | mov v => simp [shift] at s
    | put =>
      have h := action b
      change shift b = some d at s
      simp only [s] at h
      simp only [first,List.length_cons,writes]
      exact ⟨0,by simp,by omega,by omega⟩
    | inc =>
      cases e : shift b with
      | none => simp [shift,e] at s
      | some t =>
        simp [shift,e] at s
        obtain ⟨k,h,l,u⟩ := ih ((a+1)%256) t e
        simp only [first,step,List.length_cons,writes]
        exact ⟨k+1,by omega,by omega,by omega⟩
    | dec =>
      cases e : shift b with
      | none => simp [shift,e] at s
      | some t =>
        simp [shift,e] at s
        obtain ⟨k,h,l,u⟩ := ih ((a+255)%256) t e
        simp only [first,step,List.length_cons,writes]
        exact ⟨k-1,by omega,by omega,by omega⟩

def Phase (z x y pre ticks : Nat) : Prop :=
  ∃ d : Int, (x:Int)%256 = ((z:Int)+d)%256 ∧ (y:Int)%256 = ((x:Int)+d)%256 ∧
    (pre > 0 ∨ ∃ k : Int, (z:Int)%256 = k%256 ∧
       d-2*k ≤ (ticks:Int)-1 ∧ 2*k-d ≤ (ticks:Int)-1)

theorem phase (b pre : Block) (n z x y : Nat) (one : writes b = 1) (different : x ≠ y)
    (r : (iterations b n (next pre 0))[0]? = some z)
    (p : (iterations b n (next pre 0))[1]? = some x)
    (q : (iterations b n (next pre 0))[2]? = some y) :
    Phase z x y pre.length b.length := by
  match n with
  | 0 | 1 | 2 => simp [iterations,sole b _ one] at q
  | n+3 =>
    simp [iterations,sole b _ one] at p q r
    have a := action b
    cases e : shift b with
    | none =>
      rw [e] at a
      obtain ⟨v,h⟩ := a
      simp only [h] at p q
      exact (different (p.symm.trans q)).elim
    | some d =>
      simp only [e] at a
      have u := observeShift b _ _ d (a.1 (next pre 0)) (by simp [e])
      have v := observeShift b _ _ d (a.1 (next b (next pre 0))) (by simp [e])
      rw [r,p] at u
      rw [p,q] at v
      refine ⟨d,u,v,?_⟩
      cases pre with
      | cons => left; simp
      | nil =>
        obtain ⟨k,h,l,t⟩ := reflected b 0 d e
        change first b 0 = z at r
        rw [r] at h
        exact .inr ⟨k,by simpa using h,by omega,by omega⟩

theorem constraints (xs : List Nat) (fuel cost z x y : Nat)
    (space : xs.length+2 ≤ fuel) (bounded : fuel < modulus)
    (hz : z < 256) (hx : x < 256) (hy : y < 256) (different : x ≠ y)
    (r : xs[0]? = some z) (p : xs[1]? = some x) (q : xs[2]? = some y)
    (run : Run xs fuel cost) :
    xs.length+3 ≤ cost ∨ ∃ pre body : Nat,
      pre+body+3 ≤ cost ∧ 1+2*jump x y ≤ body ∧
      (2 ≤ pre ∨ 1+2*jump 0 z ≤ body) ∧
      ∃ a t : Nat, Phase z x y a t ∧ pre = 2*a ∧ body+1 = 2*t ∧
        1+jump x y ≤ t ∧ a+xs.length*(t+1)+1 ≤ fuel := by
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
      rw [← out] at p q r
      have m := movement _ _ _ _ _ active.1 hx hy different p q
      have ep := encodingLength pre
      have eb := encodingLength b
      exact .inr ⟨size pre,size b,by omega,m.1,reach b pre _ _ _ _ active.1 hz different r p q,
        pre.length,b.length,phase b pre _ _ _ _ active.1 different r p q,
        by omega,by omega,m.2,by omega⟩

end TinyProof
