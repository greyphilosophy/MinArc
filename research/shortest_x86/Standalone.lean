import Bounds

namespace ShortestX86

-- Each price includes the ELF envelope, reader and all data.
def select (literal deflate : Nat) (period : Option Nat) : Nat :=
  let prior := prefer id literal deflate
  match period with
  | none => prior
  | some p => prefer id prior p

theorem ceiling (literal deflate : Nat) (period : Option Nat) :
    select literal deflate period ≤ literal ∧
    select literal deflate period ≤ deflate := by
  cases period <;> simp [select, prefer]
  all_goals repeat first | omega | split

example : select 241 241 (some 242) = 241 := by decide
example : select 3141863 (176 + 1603 + 8 + 1020745) none = 1022532 := by decide

end ShortestX86
