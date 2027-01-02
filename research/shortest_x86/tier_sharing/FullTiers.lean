import Std

namespace MinArc.FullTiers

-- Words are opaque. Resolve each repeat against the pre-update dictionary.
inductive Event (α : Type) where
  | fresh (word : α)
  | repeatAt (index : Nat)
  | literal (word : α)

def decode {α : Type} (dict : List α) (e : Event α) : Option (α × List α) :=
  match e with
  | .literal w => some (w,dict)
  | .fresh w => some (w,w :: dict)
  | .repeatAt i => (dict[i]?).map (fun w => (w,w :: dict.eraseIdx i))

theorem repeatCorrect {α : Type} (dict : List α) (i : Nat) (word : α)
    (h : dict[i]? = some word) :
    decode dict (.repeatAt i) = some (word,word :: dict.eraseIdx i) := by
  simp [decode,h]

def tier (i : Nat) : Nat × Nat :=
  if i < 128 then (0,i) else if i < 1152 then (1,i-128) else (2,i-1152)

def rank (t : Nat × Nat) : Nat :=
  (if t.1 = 0 then 0 else if t.1 = 1 then 128 else 1152) + t.2

theorem offsets (i : Nat) (h : i < 22264) :
    rank (tier i) = i ∧ (tier i).2 <
      (if (tier i).1 = 0 then 128 else if (tier i).1 = 1 then 1024 else 32768) := by
  unfold rank tier
  split
  · simp_all
  · split <;> simp <;> omega

-- Byte charges for the packed ELF. GEO's first 4800 bytes are inside
-- the packed prefix. The loader charge is net of the implicit zero tail.
inductive Choice where | incumbent | independent | warmCold deriving DecidableEq

def total (ranks residual packed : Nat) :=
  ranks + residual + (42581-4800) + 4573 + 18253 + packed + 1076

def price : Choice → Nat
  | .incumbent => 569173
  | .independent => total 433197 651107 5571
  | .warmCold => total 433191 651107 5569

theorem measured : price .independent = 1151558 ∧ price .warmCold = 1151550 ∧
    price .warmCold + 8 = price .independent := by decide

theorem uniqueMinimum (c : Choice) :
    price .incumbent ≤ price c ∧ (price c = price .incumbent ↔ c = .incumbent) := by
  cases c <;> decide

-- Even a zero-cost residual reader cannot save this frozen residual stream.
theorem excluded (rankBytes packed : Nat) :
    price .incumbent < total rankBytes 651107 packed := by
  simp only [total, price]
  omega

theorem breakEven (residual : Nat) :
    total 433191 residual 5569 < price .incumbent ↔ residual ≤ 68729 := by
  simp only [total, price]
  omega
end MinArc.FullTiers
