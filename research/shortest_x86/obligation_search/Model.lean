import Init

namespace TinyProof

-- Straight-line blocks between branch boundaries in tiny64-v1.
inductive Op where
  | put
  | mov (v : UInt8)
  | inc
  | dec
  deriving DecidableEq, Repr

abbrev Block := List Op

def bytes : Op → List UInt8
  | .put => [0xaa]
  | .mov v => [0xb0,v]
  | .inc => [0xfe,0xc0]
  | .dec => [0xfe,0xc8]

def step (a : Nat) : Op → Nat
  | .put => a
  | .mov v => v.toNat
  | .inc => (a+1)%256
  | .dec => (a+255)%256

def next (b : Block) (a : Nat) := b.foldl step a

def writes : Block → Nat
  | [] => 0
  | .put::xs => 1 + writes xs
  | _::xs => writes xs

def output : Block → Nat → List Nat
  | [], _ => []
  | .put::xs, a => a :: output xs a
  | op::xs, a => output xs (step a op)

def size (b : Block) := (b.flatMap bytes).length

theorem count (b : Block) (a : Nat) : (output b a).length = writes b := by
  induction b generalizing a with
  | nil => rfl
  | cons o xs ih => cases o <;> simp [writes,output,ih,Nat.add_comm]

theorem blockCost (b : Block) :
    writes b ≤ size b ∧ (size b < writes b + 2 →
      ∀ a, ∀ x ∈ output b a, x = a) := by
  induction b with
  | nil => simp [writes,output,size]
  | cons o xs ih =>
    unfold size at *
    cases o
    · simp only [List.flatMap_cons, List.length_append, bytes, List.length_cons,
        List.length_nil, writes, output]
      refine ⟨by omega, ?_⟩
      intro h a x hx
      rcases List.mem_cons.mp hx with e | m
      · exact e
      · exact ih.2 (by omega) a x m
    all_goals
      simp only [List.flatMap_cons, List.length_append, bytes, List.length_cons,
        List.length_nil, writes]
      exact ⟨by omega, fun h => by omega⟩

-- All future contexts in the grammar observe just AL and appended output.
def Same (x y : Block) := ∀ a, output x a = output y a ∧ next x a = next y a

theorem appendOutput (x y : Block) (a : Nat) :
    output (x++y) a = output x a ++ output y (next x a) := by
  induction x generalizing a with
  | nil => rfl
  | cons o xs ih =>
    cases o <;> simp [output,ih,next,step]

theorem congruent (x y z : Block) (h : Same x y) : Same (x++z) (y++z) := by
  intro a
  obtain ⟨out,al⟩ := h a
  rw [appendOutput, appendOutput, out, al]
  unfold next at *
  simp [List.foldl_append,al]

theorem overwrite (o : Op) (v : UInt8) (h : o ≠ .put) :
    Same [o,.mov v] [.mov v] ∧ size [.mov v] < size [o,.mov v] := by
  cases o <;> simp_all [Same,output,next,step,size,bytes]

-- Mine an invariant of adjacent outputs. No assumption about trained weights
-- or about the first value of a reset loop is needed.
def AP (a b c : Nat) := (a+c)%256 = (b+b)%256

theorem preserved (o : Op) (a b c : Nat) (h : AP a b c) :
    AP (step a o) (step b o) (step c o) := by
  unfold AP at *
  cases o <;> simp only [step] <;> omega

theorem affine (b : Block) :
    (∃ d, ∀ a, next b a % 256 = (a+d)%256) ∨
    (∃ v, ∀ a, next b a = v) := by
  induction b with
  | nil => exact .inl ⟨0,fun _ => rfl⟩
  | cons o xs ih =>
    have eq (a : Nat) : next (o::xs) a = next xs (step a o) := rfl
    rcases ih with ⟨d,h⟩ | ⟨v,h⟩
    · cases o with
      | put => exact .inl ⟨d,h⟩
      | mov v => exact .inr ⟨next xs v.toNat,fun _ => rfl⟩
      | inc => exact .inl ⟨1+d,fun a => by rw [eq,h]; simp only [step]; omega⟩
      | dec => exact .inl ⟨255+d,fun a => by rw [eq,h]; simp only [step]; omega⟩
    · exact .inr ⟨v,fun a => h _⟩

theorem states (b : Block) (a : Nat) :
    AP (next b a) (next b (next b a)) (next b (next b (next b a))) := by
  rcases affine b with ⟨d,h⟩ | ⟨v,h⟩
  · have e := h (next b a)
    have f := h (next b (next b a))
    unfold AP
    omega
  · simp [AP,h]

def first : Block → Nat → Nat
  | [], a => a
  | .put::_, a => a
  | op::xs, a => first xs (step a op)

theorem firstAP (xs : Block) (a b c : Nat) (h : AP a b c) :
    AP (first xs a) (first xs b) (first xs c) := by
  induction xs generalizing a b c with
  | nil => exact h
  | cons o xs ih =>
    cases o <;> simp only [first]
    · exact h
    all_goals exact ih _ _ _ (preserved _ _ _ _ h)

theorem sole (xs : Block) (a : Nat) (h : writes xs = 1) :
    output xs a = [first xs a] := by
  induction xs generalizing a with
  | nil => contradiction
  | cons o xs ih =>
    cases o <;> simp only [writes,output,first] at h ⊢
    · have e : output xs a = [] := List.eq_nil_of_length_eq_zero (by rw [count]; omega)
      rw [e]
    all_goals exact ih _ h

def iterations (b : Block) : Nat → Nat → List Nat
  | 0, _ => []
  | n+1, a => output b a ++ iterations b n (next b a)

theorem iterLength (b : Block) (n a : Nat) :
    (iterations b n a).length = n * writes b := by
  induction n generalizing a with
  | zero => simp [iterations]
  | succ n ih => simp [iterations,count,ih,Nat.succ_mul,Nat.add_comm]

-- Occurrence of a non-affine triple after an arbitrary nonempty prefix.
def Broken (x : List Nat) : Prop :=
  ∃ i a b c, x[i]? = some a ∧ x[i+1]? = some b ∧ x[i+2]? = some c ∧ ¬ AP a b c

theorem regular (b : Block) (h : writes b = 1) (n a : Nat) :
    ¬ Broken (iterations b n (next b a)) := by
  induction n generalizing a with
  | zero => simp [Broken,iterations]
  | succ n ih =>
    rintro ⟨i,u,v,w,p,q,r,bad⟩
    simp only [iterations,sole b _ h,List.singleton_append] at p q r
    cases i with
    | succ i =>
      exact ih (next b a) ⟨i,u,v,w,by simpa using p,by simpa using q,by simpa using r,bad⟩
    | zero =>
      cases n with
      | zero => simp [iterations] at q
      | succ n =>
        cases n with
        | zero => simp [iterations,sole b _ h] at r
        | succ n =>
          simp [iterations,sole b _ h] at p q r
          exact bad (by rw [← p,← q,← r]; exact firstAP b _ _ _ (states b a))

def modulus : Nat := 18446744073709551616

-- Only LOOP modifies RCX. A fall-through is possible precisely at zero.
def counter (initial ticks : Nat) := (initial + modulus - ticks) % modulus

theorem tick (n t : Nat) (h : t < modulus) :
    counter n (t+1) = (counter n t + modulus - 1) % modulus := by
  unfold counter modulus at *
  omega

theorem fall (n t : Nat) (hn : n < modulus) (ht : 0 < t)
    (fuel : t < modulus) (exit : counter n t = 0) : t = n := by
  unfold counter modulus at *
  omega

-- A second distinct loop site can only be entered after the first fell
-- through. The final loop must fall through too, even with nested backedges.
theorem noSecond (n t u : Nat) (hn : n < modulus) (ht : 0 < t)
    (later : t < u) (fuel : u < modulus)
    (x : counter n t = 0) (y : counter n u = 0) : False := by
  have a := fall n t hn ht (by omega) x
  have b := fall n u hn (by omega) fuel y
  omega

-- A structured execution contract. Relax the post-loop AL to an arbitrary
-- value. This enlarges the lower-bound domain without admitting false minima.
inductive Run (target : List Nat) (fuel : Nat) : Nat → Prop where
  | literal (enough : target.length+2 ≤ fuel) : Run target fuel (target.length+3)
  | flat (xs : Block) (out : output xs 0 = target)
      (time : xs.length+1 ≤ fuel) : Run target fuel (size xs+1)
  | loop (pre body post : Block) (al t : Nat)
      (disp : size body + 2 ≤ 128) (positive : t > 0)
      (time : pre.length + t*(body.length+1) + post.length + 1 ≤ fuel)
      (exit : counter target.length t = 0)
      (out : output pre 0 ++ iterations body t (next pre 0) ++ output post al = target) :
      Run target fuel (size pre + size body + size post + 3)
  | many (cost t u : Nat) (ht : t > 0) (later : t < u) (time : u ≤ fuel)
      (x : counter target.length t = 0) (y : counter target.length u = 0) :
      Run target fuel cost

theorem partition (n a b c : Nat) (hn : 0 < n)
    (length : a + n*b + c = n) :
    (b = 0 ∧ a+c = n) ∨ (b = 1 ∧ a = 0 ∧ c = 0) := by
  by_cases zero : b = 0
  · simp_all
  have lo := Nat.mul_le_mul_left n (show 1 ≤ b by omega)
  have hi : b < 2 := by
    apply Nat.lt_of_not_ge
    intro ge
    have := Nat.mul_le_mul_left n ge
    omega
  simp only [Nat.mul_one] at lo
  omega

theorem literalMinimum (xs : List Nat) (fuel : Nat)
    (space : xs.length+2 ≤ fuel)
    (bounded : fuel < modulus) (broken : Broken xs.tail) :
    Run xs fuel (xs.length+3) ∧ ∀ cost, Run xs fuel cost → xs.length+3 ≤ cost := by
  refine ⟨.literal space, ?_⟩
  intro cost run
  have hn : xs.length < modulus := by omega
  cases run with
  | literal _ => omega
  | many _ t u ht later time x y =>
    exact (noSecond _ t u hn ht later (by omega) x y).elim
  | flat b out time =>
    have len := count b 0
    rw [out] at len
    apply Nat.le_of_not_gt
    intro small
    have zeros := (blockCost b).2 (by omega) 0
    rw [out] at zeros
    obtain ⟨i,a,b',c,p,q,r,bad⟩ := broken
    have z (v : Nat) (m : v ∈ xs.tail) := zeros v (List.mem_of_mem_tail m)
    exact bad (by rw [z a (List.mem_of_getElem? p),z b' (List.mem_of_getElem? q),
      z c (List.mem_of_getElem? r)]; rfl)
  | loop p b s al t disp positive time exit out =>
    rw [Nat.mul_add,Nat.mul_one] at time
    have eq := fall _ t hn positive (by omega) exit
    subst t
    have len := congrArg List.length out
    simp only [List.length_append, count, iterLength] at len
    rcases partition _ _ _ _ positive len with empty | active
    · have cp := (blockCost p).1
      have := (blockCost s).1
      omega
    · have left : output p 0 = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.1])
      have right : output s al = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.2])
      rw [left,right,List.nil_append,List.append_nil] at out
      generalize xs.length = k at out
      cases k with
      | zero => simp [iterations] at out; subst xs; simp at positive
      | succ k =>
        rw [iterations,sole b _ active.1,List.singleton_append] at out
        rw [← out,List.tail_cons] at broken
        exact (regular b active.1 k _ broken).elim

end TinyProof
