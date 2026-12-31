import Std

namespace Obligations

-- Independent of the evidence and the search order. True selects columns.
abbrev Key := Fin 10 × Bool
def names : Vector String 10 := #v["two-strong", "state", "recall", "words",
  "joint", "wide-words", "wide-joint", "conditional", "medium", "large"]
def domain : List Key :=
  (List.finRange 10).flatMap fun i => [(i,true), (i,false)]

theorem covers : ∀ k : Key, k ∈ domain := by
  rintro ⟨i,b⟩
  have hi : ∀ j : Fin 10, j ∈ List.finRange 10 := by decide
  cases b <;> simp [domain, hi]

-- Also cover arbitrary additional charged bytes at the same base price.
abbrev Program := Key × Nat
def cost (price : Key → Nat) (p : Program) := price p.1 + p.2
def NonOptimal (price : Key → Nat) (valid : Program → Prop) (w : Program) :=
  ∃ p, valid p ∧ cost price p < cost price w

def pending (floor : Key → Nat) (limit : Nat) :=
  domain.filter fun k => decide (floor k < limit)

theorem outstanding (floor : Key → Nat) (limit : Nat) (k : Key) :
    k ∈ pending floor limit ↔ floor k < limit := by
  simp [pending, covers k]

theorem complete (price floor : Key → Nat) (valid : Program → Prop)
    (sound : ∀ k, floor k ≤ price k) (w : Program) (ok : valid w)
    (closed : pending floor (cost price w) = []) :
    valid w ∧ ¬ NonOptimal price valid w := by
  refine ⟨ok, ?_⟩
  rintro ⟨p, _, lt⟩
  have h := (outstanding floor (cost price w) p.1).mpr
    (Nat.lt_of_le_of_lt (Nat.le_trans (sound p.1) (Nat.le_add_right _ p.2)) lt)
  simp [closed] at h

theorem witness (price : Key → Nat) (valid : Program → Prop)
    (p w : Program) (ok : valid p) (lt : cost price p < cost price w) :
    NonOptimal price valid w := ⟨p, ok, lt⟩

-- Exact measurement tightens a lower bound. Missing evidence stays open.
def tighten (floor : Key → Nat) (seen : Key → Option Nat) (k : Key) :=
  (seen k).getD (floor k)

theorem safe (price floor : Key → Nat) (seen : Key → Option Nat)
    (low : ∀ k, floor k ≤ price k)
    (faithful : ∀ k n, seen k = some n → n = price k) (k : Key) :
    tighten floor seen k ≤ price k := by
  unfold tighten
  cases h : seen k with
  | none => exact low k
  | some n => exact Nat.le_of_eq (faithful k n h)

def schedule (floor : Key → Nat) (limit : Nat) :=
  (pending floor limit).mergeSort fun a b => floor a ≤ floor b

theorem scheduled (floor : Key → Nat) (limit : Nat) (k : Key) :
    k ∈ schedule floor limit ↔ floor k < limit := by
  simp [schedule, outstanding]

-- Deliberate redundant byte and duplicate block.
example (price : Key → Nat) (k : Key) :
    NonOptimal price (fun _ => True) (k,1) :=
  witness _ _ (k,0) _ trivial (by simp [cost])
example (price : Key → Nat) (k : Key) (n : Nat) (h : 0 < n) :
    NonOptimal price (fun _ => True) (k,n+n) :=
  witness _ _ (k,n) _ trivial (by simp [cost]; omega)
example : (9,true) ∈ pending (tighten (fun _ => 0) (fun _ => none)) 1 := by decide
example : (9,false) ∉ domain.filter (fun k => k.2) := by decide

end Obligations

namespace Obligations

def fixed : Nat := (42267 - 4800) + 4573 + (18253 - 4) + 1080
def label (k : Key) := names[k.1] ++ (if k.2 then ":columns" else ":plain")

-- With only the arithmetic stream known, even a zero-byte reader is allowed.
def lower (main : Vector Nat 10) (k : Key) := fixed + main[k.1]
def charge (main : Vector Nat 10) (packed : Vector (Nat × Nat) 10) (k : Key) :=
  lower main k + if k.2 then packed[k.1].1 else packed[k.1].2

theorem conservative (m : Vector Nat 10) (p : Vector (Nat × Nat) 10) (k : Key) :
    lower m k ≤ charge m p k := Nat.le_add_right _ _

end Obligations
