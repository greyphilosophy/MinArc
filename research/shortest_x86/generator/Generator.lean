import Std
namespace Generator

inductive Tree where
  | leaf (row : Nat)
  | fork (even odd : Tree)

def read : Tree → Nat → Nat
  | .leaf r, _ => r
  | .fork a b, i => if i % 2 = 0 then read a (i/2) else read b (i/2)

noncomputable def build : Nat → (Nat → Nat) → Tree
  | 0, f => .leaf (f 0)
  | d+1, f => by
    classical
    exact if ∀ j < 2^(d+1), f j = f 0 then .leaf (f 0)
      else .fork (build d (fun j => f (2*j))) (build d (fun j => f (2*j+1)))

theorem recover (d : Nat) (f : Nat → Nat) (i : Nat) (h : i < 2^d) :
    read (build d f) i = f i := by
  induction d generalizing f i with
  | zero => simp at h; simp [build, read, show i = 0 by omega]
  | succ d ih =>
    rw [build]
    split
    · rename_i same
      exact (same i h).symm
    · rw [Nat.pow_succ] at h
      simp only [read]
      split
      · rw [ih _ _ (by omega)]
        exact congrArg f (by omega)
      · rw [ih _ _ (by omega)]
        exact congrArg f (by omega)

abbrev History := Fin 256 × Fin 256
def key (f : History → Nat) (h : History) := (f h, fun x => f (h.2,x))

-- Each write to the shared transition slot agrees with all earlier writes.
theorem coherent (f : History → Nat) (a b : History) (eq : key f a = key f b)
    (x : Fin 256) : key f (a.2,x) = key f (b.2,x) := by
  have e := congrFun (congrArg Prod.snd eq) x
  exact Prod.ext e rfl

def run (step : Nat → Fin 256 → Nat) (q : Nat) (xs : List (Fin 256)) :=
  xs.foldl step q

def probability (counts : Fin 256 → Nat) (x : Fin 256) :=
  (counts x, ((List.finRange 256).map counts).sum)

theorem exactFutures (s t : Nat → Fin 256 → Nat) (p r : Nat → Fin 256 → Nat)
    (edges : ∀ q x, s q x = t q x) (cells : ∀ q x, p q x = r q x)
    (q : Nat) (xs : List (Fin 256)) (x : Fin 256) :
    probability (p (run s q xs)) x = probability (r (run t q xs)) x := by
  rw [show s = t from funext fun i => funext (edges i),
      show p = r from funext fun i => funext (cells i)]

end Generator
