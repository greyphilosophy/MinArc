import Std

/- Eight KiB, zero-based. A shuffle gathers each residue class in order.
   Work on indices so the result holds for every possible byte array. -/
namespace MinArc.Guild.Planes

abbrev Index := Fin 8192
abbrev Block := Index → UInt8

def p2 (i : Index) : Index := ⟨i.val % 4096 * 2 + i.val / 4096, by omega⟩
def p4 (i : Index) : Index := ⟨i.val % 2048 * 4 + i.val / 2048, by omega⟩
def p8 (i : Index) : Index := ⟨i.val % 1024 * 8 + i.val / 1024, by omega⟩

def power : Nat → Index → Index
  | 0, i => i
  | k+1, i => p2 (power k i)

theorem twice (i : Index) : p4 i = power 2 i := by
  apply Fin.ext
  simp only [power, p2, p4]
  omega

theorem thrice (i : Index) : p8 i = power 3 i := by
  apply Fin.ext
  simp only [power, p2, p8]
  omega

theorem period (i : Index) : power 13 i = i := by
  apply Fin.ext
  simp only [power, p2]
  omega

theorem add (a b : Nat) (i : Index) :
    power (a+b) i = power a (power b i) := by
  induction a with
  | zero => simp [power]
  | succ a ih => rw [Nat.succ_add, power, ih, power]

theorem reduce (a : Nat) (i : Index) : power a i = power (a%13) i := by
  by_cases h : a < 13
  · rw [Nat.mod_eq_of_lt h]
  · have e : a = a - 13 + 13 := by omega
    calc
      power a i = power (a-13+13) i := congrArg (fun n => power n i) e
      _ = power (a-13) i := by rw [add, period]
      _ = power ((a-13)%13) i := reduce (a-13) i
      _ = power (a%13) i := by rw [show (a-13)%13 = a%13 by omega]
termination_by a
decreasing_by omega

inductive Op where
  | two | four | eight

def bits : Op → Nat
  | .two => 1
  | .four => 2
  | .eight => 3

def index : Op → Index → Index
  | .two => p2
  | .four => p4
  | .eight => p8

def run : List Op → Block → Block
  | [], x => x
  | op :: ops, x => run ops (x ∘ index op)

theorem normal (ops : List Op) (x : Block) (i : Index) :
    run ops x i = x (power (ops.map bits).sum i) := by
  induction ops generalizing x with
  | nil => rfl
  | cons op ops ih =>
    rw [run, ih, Function.comp_apply, List.map_cons, List.sum_cons, add]
    cases op with
    | two => rfl
    | four => simp only [index, bits, twice]
    | eight => simp only [index, bits, thrice]

def key (ops : List Op) := (ops.map bits).sum % 13

theorem rewrite (xs ys : List Op) (h : key xs = key ys) (x : Block) :
    run xs x = run ys x := by
  funext i
  rw [normal, normal, reduce, reduce (ys.map bits).sum]
  unfold key at h
  rw [h]

theorem commute (ops : List Op) (f : UInt8 → UInt8) (x : Block) :
    run ops (f ∘ x) = f ∘ run ops x := by
  funext i
  simp only [normal, Function.comp_apply]

theorem undo (ops : List Op) (x : Block) :
    run ops x ∘ power (13 - key ops) = x := by
  funext i
  rw [Function.comp_apply, normal, reduce, ← add]
  have h : (ops.map bits).sum % 13 + (13 - key ops) = 13 := by unfold key; omega
  rw [h, period]

theorem append (a b : List Op) (x : Block) :
    run (a ++ b) x = run b (run a x) := by
  induction a generalizing x with
  | nil => rfl
  | cons op ops ih => simp only [List.cons_append, run, ih]

theorem around (a b c d : List Op) (f : UInt8 → UInt8)
    (h : key (a ++ b) = key (c ++ d)) (x : Block) :
    run b (f ∘ run a x) = run d (f ∘ run c x) := by
  rw [commute, commute d, ← append, ← append c, rewrite _ _ h]

example (x : Block) : run [.eight,.eight,.four,.eight,.eight] x = run [.two] x :=
  rewrite _ _ (by decide) x

-- SFX emits one inverse gather for a maximal run of plane operations.
-- The gather reads from the index obtained by rotating right by k bits.
theorem inverseIndex (k : Nat) (hk : k < 13) (i : Index) :
    (power (13-k) i).val = i.val % (2^k) * (8192 / 2^k) + i.val / (2^k) := by
  have cases13 : k = 0 ∨ k = 1 ∨ k = 2 ∨ k = 3 ∨ k = 4 ∨ k = 5 ∨ k = 6 ∨
      k = 7 ∨ k = 8 ∨ k = 9 ∨ k = 10 ∨ k = 11 ∨ k = 12 := by omega
  rcases cases13 with h|h|h|h|h|h|h|h|h|h|h|h|h <;> subst k <;>
    simp only [Nat.reduceSub, Nat.reducePow, Nat.reduceDiv, power, p2] <;> omega

end MinArc.Guild.Planes
