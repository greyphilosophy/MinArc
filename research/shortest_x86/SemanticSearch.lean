import Std

namespace SemanticSearch

-- Equality on observable outputs with explicit continuation invariants.
def Equivalent {S O : Type} (observe : S → O) (admit : S → Prop) (p q : S → S) :=
  ∀ s, admit s → observe (p s) = observe (q s)

theorem extend {S O : Type} (obs : S → O) (a : S → Prop) (p q : S → S)
    (tail : S → S) (h : Equivalent obs a p q)
    (stable : ∀ x y, obs x = obs y → obs (tail x) = obs (tail y)) :
    Equivalent obs a (tail ∘ p) (tail ∘ q) :=
  fun s hs => stable _ _ (h s hs)

-- Reuse the end-of-mask register for the first arithmetic word.
theorem wordPointer (endPtr : BitVec 32) :
    endPtr - 121 + 125 = endPtr + 4 := by bv_decide

theorem endPointer (mask : BitVec 32) :
    mask + 32 * 8 = mask + 256 := by rfl

-- One pointer may be saved across any region preserving the protected stack.
-- Stack contents below the active pointer are deliberately not observed.
def carry {T U : Type} (x : T) (run : U → U) (s : U) (stack : List T) :=
  match x :: stack with
  | [] => (x,run s,stack)
  | y::rest => (y,run s,rest)

theorem carried {T U : Type} (x : T) (run : U → U) (s : U) (stack : List T) :
    carry x run s stack = (x,run s,stack) := by rfl

-- Injective physical assignments preserve reads and functional writes.
abbrev Reg := Fin 10
def correspond (ρ : Reg → Reg) (orig mapped : Reg → BitVec 64) :=
  ∀ i, mapped (ρ i) = orig i

def write (r : Reg → BitVec 64) (i : Reg) (v : BitVec 64) :=
  fun j => if i = j then v else r j

theorem rename (ρ : Reg → Reg) (inj : ∀ i j, ρ i = ρ j → i = j)
    (r s : Reg → BitVec 64) (rel : correspond ρ r s) (i : Reg) (v : BitVec 64) :
    correspond ρ (write r i v) (write s (ρ i) v) := by
  intro j
  by_cases h : i = j
  · simp [write,h]
  · have ne : ρ i ≠ ρ j := fun e => h (inj i j e)
    simp [write,h,ne,rel j]

theorem budget (p q overhead limit : Nat) (le : p ≤ q) (fits : q + overhead ≤ limit) :
    p + overhead ≤ limit := by omega

-- Lower bounds compose across pricing regions without assuming every
-- candidate has a valid execution. A valid minimizer must be witnessed.
def Fits (rows : List (List Nat)) (n : Nat) := ∃ row ∈ rows, n ∈ row

theorem least (rows : List (List Nat)) (n : Nat) (found : Fits rows n)
    (bound : ∀ row ∈ rows, ∀ m ∈ row, n ≤ m) :
    Fits rows n ∧ ¬ ∃ m, Fits rows m ∧ m < n := by
  refine ⟨found, ?_⟩
  rintro ⟨m,⟨row,hr,hm⟩,h⟩
  exact Nat.not_lt_of_ge (bound row hr m hm) h

end SemanticSearch

namespace SemanticSearch

-- On the fall-through edge the subtraction's zero flag is set.
theorem shareZero (old written : BitVec 64) (stack : List (BitVec 64))
    (zero : (old - written == 0) = true) :
    (old - written) :: stack = (0 : BitVec 64) :: stack := by
  simp [beq_iff_eq.mp zero]

-- A store followed by a reload from the same preserved slot is a
-- valid recursive replacement for any later use of the saved value.
theorem spill_chain {V : Type} (x : V) (s : List V) (n : Nat)
    (segment : List V → List V) (preserve : ∀ tail, segment (x::tail) = x::tail) :
    Nat.rec (motive := fun _ => List V) (x :: s) (fun _ l => segment l) n = x :: s := by
  induction n with
  | zero => rfl
  | succ _ ih => exact (congrArg segment ih).trans (preserve _)

end SemanticSearch
