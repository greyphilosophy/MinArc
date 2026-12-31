import Std
namespace LearningDynamics

structure Cell where
  a : Int
  b : Int
  d : Int
  c : Int

def step (r : Cell) (s x : Int) := (r.a*s+r.b*x)/r.d+r.c*x

theorem count (s x : Int) : step ⟨1,0,1,1⟩ s x = s+x := by simp [step]
theorem gradient (s x k : Int) : step ⟨1,0,1,k⟩ s x = s+k*x := by simp [step]
theorem momentum (s x : Int) : step ⟨3,0,4,1⟩ s x = 3*s/4+x := by simp [step]
theorem monitor (s x : Int) :
    step ⟨31,1,32,0⟩ s x = s+(x-s)/32 ∧
    step ⟨511,1,512,0⟩ s x = s+(x-s)/512 := by
  simp [step]
  omega

-- Identical updates, initial states and inputs permit exact state sharing.
theorem share {S X : Type} (f : S → X → S) (s : S) (xs : List X) :
    xs.foldl (fun p x => (f p.1 x, f p.2 x)) (s,s) =
    (xs.foldl f s,xs.foldl f s) := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => exact ih (f s x)

theorem causal {S X : Type} (f : S → X → S) (a b : S)
    (xs ys : List X) (init : a=b) (channel : xs=ys) :
    xs.foldl f a = ys.foldl f b := by rw [init,channel]

def adjust (w rate err decay : Int) :=
  max (-524288) (min 524288 (w+(rate*err).tdiv 256-(decay*w).tdiv 4096))

theorem bounded (w rate err decay : Int) :
    -524288 ≤ adjust w rate err decay ∧ adjust w rate err decay ≤ 524288 := by
  unfold adjust
  omega

-- Formal product rule over integer tangent pairs, assuming the local
-- prediction tangent dp. The IEEE implementation is tested separately.
structure Jet where
  v : Int
  t : Int

def mul (x y : Jet) : Jet := ⟨x.v*y.v,x.t*y.v+x.v*y.t⟩
def add (x y : Jet) : Jet := ⟨x.v+y.v,x.t+y.t⟩
theorem tangent (w dw rate dr d dd e dp : Int) :
    (add (mul ⟨1-d,-dd⟩ ⟨w,dw⟩) (mul ⟨rate,dr⟩ ⟨e,-dp⟩)).t =
    -dd*w+(1-d)*dw+(dr*e+rate*(-dp)) := rfl

def best (n : Nat) (xs : List Nat) := xs.foldl min n
theorem retain (n : Nat) (xs : List Nat) : best n xs ≤ n := by
  induction xs generalizing n with
  | nil => exact Nat.le_refl n
  | cons x xs ih => exact Nat.le_trans (ih (min n x)) (Nat.min_le_left n x)

theorem prune (inc fixed body lower : Nat) (h : lower ≤ body)
    (safe : inc ≤ fixed+lower) : min inc (fixed+body) = inc :=
  Nat.min_eq_left (by omega)

def total (fixed : Nat) (row : Nat × Nat) := fixed+1+4*row.1+row.2

theorem calgary :
    best 622250 ([(1,560186),(2,560265),(3,560283),(4,560444),(1,560033)].map
      (total 61768)) = 621806 := by decide
theorem canterbury :
    best 328784 ([(1,308808),(2,308403),(3,308371),(4,308394),(1,308757)].map
      (total 19859)) = 328243 := by decide
theorem net : 621806+328243+985 = 622250+328784 := by decide

theorem executable :
    best (1102+12794+497026+5242+37781+18275)
      [1102+12983+497088+5242+37781+18275,
       1102+12835+497026+5218+37781+18275,
       1102+13017+497088+5218+37781+18275] = 572220 := by decide

end LearningDynamics
