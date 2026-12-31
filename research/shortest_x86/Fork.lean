import Std
namespace CalgaryFork

-- List positions 27..46 are dialog boxes, 47..66 their item lists.
def physical (i : Nat) :=
  if i < 27 then i else if i < 47 then 2*i-27 else if i < 67 then 2*i-66 else i

def directory (i : Nat) :=
  if i < 27 ∨ 67 ≤ i then i
  else if i%2 = 1 then (i+27)/2 else (i+66)/2

theorem permutation (i : Nat) (h : i < 96) :
    physical i < 96 ∧ directory (physical i) = i ∧ physical (directory i) = i := by
  have all : ∀ j : Fin 96, physical j.val < 96 ∧ directory (physical j.val) = j.val ∧ physical (directory j.val) = j.val := by decide
  exact all ⟨i,h⟩

-- Each record includes its own four-byte length field.
def offset : List Nat → Nat
  | [] => 0
  | n :: rest => 4+n+offset rest

theorem advance (ns : List Nat) (n : Nat) :
    offset (ns ++ [n]) = offset ns + 4 + n := by
  induction ns with
  | nil => simp [offset]
  | cons m ms ih => simp only [List.cons_append,offset,ih]; omega

theorem earlier (ns : List Nat) (h : 256 + offset ns ≤ 245484) :
    256 + offset ns < 245639 ∧ offset ns < 2^24 := by omega

theorem bytes (x : Nat) (h : x < 2^24) :
    ((x/65536)%256)*65536 + ((x/256)%256)*256 + x%256 = x := by omega

-- Skip only interval coding. Both predictors still observe the known label.
theorem feed {S : Type} (update : S → Bool → S) (s : S) (implied actual : Bool)
    (agrees : implied = actual) : update s implied = update s actual := by rw [agrees]

def cost (reader main : Nat) := 1102 + reader + main + 4628 + 37781 + 18275
theorem net : cost 12928 497026 = cost 13038 496854 + 62 := by decide
end CalgaryFork

namespace CalgaryFork
theorem alignEntry (address : Nat) (h : address % 2 = 0) (d : Nat) :
    d / 2 * 2 = address ↔ d = address ∨ d = address + 1 := by omega

def prices := [cost 12928 497026, cost 13045 496854, cost 13038 496854,
               cost 13146 496757, cost 13127 496757]

theorem minimum : 571670 ∈ prices ∧ ∀ n ∈ prices, 571670 ≤ n := by
  simp only [prices,List.mem_cons,List.not_mem_nil]
  constructor
  · right; right; right; right; left; decide
  · intro n h
    rcases h with rfl | rfl | rfl | rfl | rfl | h <;> first | contradiction | decide

theorem jumpPayment : cost 13038 496854 = cost 13127 496757 + 8 := by decide
end CalgaryFork
