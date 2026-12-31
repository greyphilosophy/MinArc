import Init
namespace Joint

-- A hidden unit at position i reads the very same mask after recoding.
theorem reuse {M D S : Type} (decode : D → M) (encode : M → D)
    (ok : ∀ m, decode (encode m) = m) (gate : M → S → S) (m : M)
    (xs : List S) :
    xs.map (gate (decode (encode m))) = xs.map (gate m) := by rw [ok]

theorem transpose {α : Type} (t : Fin 256 → Fin 4 → α) (r : Fin 256) (c : Fin 4) :
    (fun j i => t i j) c r = t r c := rfl

def cost (main packed digits : Nat) :=
  main + packed + 973 + digits + 4573 + 37781 + 18253 - 4

theorem independent (main packed d : Nat) (h : 107 ≤ d) :
    cost main packed 107 ≤ cost main packed d := by unfold cost; omega

theorem product (rows : List (Nat × Nat)) (n : Nat)
    (bound : ∀ p ∈ rows, n ≤ cost p.1 p.2 107)
    (p : Nat × Nat) (hp : p ∈ rows) (d : Nat) (hd : 107 ≤ d) :
    n ≤ cost p.1 p.2 d := Nat.le_trans (bound p hp) (independent _ _ _ hd)
end Joint

namespace Joint
def rows : List (Nat × Nat) := [(496335, 13241), (496335, 13239), (496322, 13247), (496322, 13243), (496322, 13276), (496322, 13259), (496324, 13290), (496324, 13282), (496351, 13243), (496351, 13249), (496352, 13255), (496352, 13254)]
def best := 571248
theorem measured : (496322,13243) ∈ rows ∧ cost 496322 13243 107 = best ∧
    ∀ p ∈ rows, best ≤ cost p.1 p.2 107 := by decide

theorem minimum (p : Nat × Nat) (hp : p ∈ rows) (d : Nat) (hd : 107 ≤ d) :
    best ≤ cost p.1 p.2 d := product rows best measured.2.2 p hp d hd
end Joint
