import Init
namespace MinArc.Witness

-- X is the exact manifest in canonical filename order with contents. A description includes every
-- charged byte, including installation when the comparison requires it.
structure Language (D X : Type) where
  read : D → Option X
  cost : D → Nat

variable {D E X : Type}
def Valid (L : Language D X) (x : X) (n : Nat) :=
  ∃ d, L.read d = some x ∧ L.cost d = n
def Lower (L : Language D X) (x : X) (n : Nat) :=
  ∀ m, Valid L x m → n ≤ m
def Optimal (L : Language D X) (x : X) (n : Nat) :=
  Valid L x n ∧ Lower L x n

variable {L : Language D X} {M : Language E X} {x : X} {n m k : Nat}

theorem counterexample (better : Valid L x m)
    (lt : m < n) : ¬ Optimal L x n ∧ ∀ o, Optimal L x o → n - m ≤ n - o := by
  constructor
  · exact fun h => (Nat.not_le_of_lt lt) (h.2 m better)
  · intro o h
    exact Nat.sub_le_sub_left (h.2 m better) n

-- Translate every successful description, charging the entire adapter.
structure Translation (A : Language D X) (B : Language E X) (fee : Nat) where
  send : D → E
  correct : ∀ d y, A.read d = some y → B.read (send d) = some y
  bound : ∀ d, B.cost (send d) ≤ A.cost d + fee

theorem simulate (t : Translation L M k) (src : Valid L x n) :
    ∃ p, Valid M x p ∧ p ≤ n + k := by
  obtain ⟨d,h,rfl⟩ := src
  exact ⟨_, ⟨t.send d,t.correct d x h,rfl⟩, t.bound d⟩

theorem extension (t : Translation L M 0) (src : Valid L x n)
    (opt : Optimal M x m) : m ≤ n := by
  obtain ⟨p,v,b⟩ := simulate t src
  exact Nat.le_trans (opt.2 p v) b

-- An external witness refutes an internal optimum only with a charged bridge.
theorem bridge (t : Translation L M k) (src : Valid L x n)
    (gain : n + k < m) : ¬ Optimal M x m := by
  obtain ⟨p,v,b⟩ := simulate t src
  exact (counterexample v (Nat.lt_of_le_of_lt b gain)).1

-- A reversible second stage must reconstruct the original residual exactly.
theorem residual {R S : Type} (decode : R → Option X) (undo : S → Option R)
    (r : R) (s : S) (ok : decode r = some x) (back : undo s = some r)
    (fixed raw packed overhead : Nat) :
    (undo s >>= decode) = some x ∧
    (fixed + packed + overhead < fixed + raw ↔ packed + overhead < raw) := by
  constructor
  · simp [back,ok]
  · omega

-- Any second-stage program with a priced representation in the language
-- would contradict optimality if it could shorten the charged residual.
theorem noRepack {R S : Type} (decode : R → Option X) (undo : S → Option R)
    (r : R) (s : S) (ok : decode r = some x) (back : undo s = some r)
    (fixed raw packed overhead : Nat)
    (allowed : (undo s >>= decode) = some x → Valid L x (fixed + packed + overhead))
    (opt : Optimal L x (fixed + raw)) : raw ≤ packed + overhead := by
  obtain ⟨recovered, _⟩ := residual decode undo r s ok back fixed raw packed overhead
  have bound := opt.2 _ (allowed recovered)
  omega

theorem certificate (v : Valid L x n) (lb : Lower L x n) :
    Optimal L x n ∧ ∀ o, Optimal L x o → o = n := by
  exact ⟨⟨v,lb⟩,fun _ h => Nat.le_antisymm (h.2 n v) (lb _ h.1)⟩

-- A complete true gap splits into search loss and representation loss.
theorem split (src : Valid L x n) (a : Optimal L x m)
    (b : Optimal M x k) (t : Translation L M 0) :
    n-k = (n-m)+(m-k) ∧ k ≤ m ∧ m ≤ n := by
  have h := extension t a.1 b
  have g := a.2 n src
  omega
-- A concrete tagged union of two decoders. Preinstalled interpreters may
-- charge just a tag, portable ones must also pay for any adapter they ship.
def joint (A : Language D X) (B : Language E X) (left right : Nat) :
    Language (Sum D E) X where
  read := Sum.elim A.read B.read
  cost := Sum.elim (fun d => A.cost d + left) (fun e => B.cost e + right)

def inject (A : Language D X) (B : Language E X) (a b : Nat) :
    Translation B (joint A B a b) b where
  send := Sum.inr
  correct := fun _ _ ok => ok
  bound := fun _ => Nat.le_refl _

-- An actual additional option with its own charge, not a free oracle.
theorem taggedWitness (A : Language D X) (B : Language E X)
    (a b : Nat) (ok : Valid B x m) (win : m+b < n+a) :
    ¬ Optimal (joint A B a b) x (n+a) :=
  bridge (inject A B a b) ok win

-- The measured scores alone admit either extreme. Even a valid smaller
-- incumbent need not determine the optimum of the original language.
def pair (a b : Nat) : Language Bool Unit where
  read := fun _ => some ()
  cost := fun choose => if choose then a else b

theorem ambiguity (lo hi : Nat) (h : lo < hi) :
    Optimal (pair hi hi) () hi ∧ Valid (pair hi lo) () hi ∧
    Optimal (pair hi lo) () lo ∧ ¬ Optimal (pair hi lo) () hi := by
  have v : Valid (pair hi lo) () lo := ⟨false,rfl,rfl⟩
  refine ⟨⟨⟨true,rfl,rfl⟩,?_⟩, ⟨true,rfl,rfl⟩, ⟨v,?_⟩,(counterexample v h).1⟩
  · rintro _ ⟨b,_,rfl⟩
    cases b <;> exact Nat.le_refl _
  · rintro _ ⟨b,_,rfl⟩
    cases b
    · exact Nat.le_refl _
    · exact Nat.le_of_lt h

-- Conditional on reconstruction evidence, under one portable archive rule.
theorem calgary (v : Valid L x 511909) :
    ¬ Optimal L x 634064 ∧ ∀ o, Optimal L x o → 122155 ≤ 634064 - o :=
  counterexample v (by decide)

end MinArc.Witness
