import Std
namespace Typeset

-- A predicted boundary has a temporary high-bit marker until the second pass.
def nextWidth (width : Nat → Nat) : List Nat → Nat
  | [] => 0
  | b :: bs =>
    if 33 ≤ b ∧ b < 128 then width b + nextWidth width bs else 0

def resolved (wrap : Bool) := if wrap then 10 else 32

-- The next word has the same width before and after resolving the next
-- candidate marker, independent of whether it becomes a space or LF.
theorem stable (width : Nat → Nat) (front suffix : List Nat)
    (context : Nat) (wrap : Bool) :
    nextWidth width (front ++ (128 + context) :: suffix) =
    nextWidth width (front ++ resolved wrap :: suffix) := by
  induction front with
  | nil =>
    have a : ¬ (33 ≤ 128 + context ∧ 128 + context < 128) := by omega
    have b : ¬ (33 ≤ resolved wrap ∧ resolved wrap < 128) := by
      cases wrap <;> decide
    simp [nextWidth,a,b]
  | cons c cs ih => simp only [List.cons_append,nextWidth,ih]

def row (column word context : Nat) :=
  min 63 ((column + word*3/4)/13) * 32 + context

theorem fits (column word context : Nat) (h : context < 20) :
    row column word context < 2048 := by
  unfold row
  omega

theorem accumulator (n : Nat) (h : n ≤ 768771) : 26*n*4 < 2^31 := by omega

theorem bank (phase byte : Nat) :
    19000 + phase%16*256 + byte%256 < 24064 := by omega

def cost (reader main side : Nat) := 1102 + reader + main + side + 37781 + 18275
theorem saving : cost 12794 497026 5242 = cost 12928 497026 4628 + 480 := by decide

end Typeset

namespace Typeset
def linked := [572220, cost 12928 497026 4628, cost 13085 496945 4628,
               cost 13147 496903 4628, cost 12959 497004 4628]

theorem measured : 571740 ∈ linked ∧ ∀ n ∈ linked, 571740 ≤ n := by
  simp only [linked,List.mem_cons,List.not_mem_nil]
  constructor
  · right; left; decide
  · intro n h
    rcases h with rfl | rfl | rfl | rfl | rfl | h <;> first | contradiction | decide
end Typeset
