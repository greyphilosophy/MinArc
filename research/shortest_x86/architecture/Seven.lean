import Init
namespace Seven

-- The 18 upstream feature coefficients occupy the low slots in each row.
-- The second stage can address seven of the sixteen selected rows.
def route (stride : Nat) (bank : Fin 7) := stride * bank.val
def slot (i : Fin 16) := 18+i.val

theorem fits (b : Fin 7) (s : Nat) (h : s = 1 ∨ s = 2) :
    route s b < 16 := by
  unfold route
  rcases h with rfl|rfl <;> omega

theorem distinct (a b : Fin 7) (s : Nat) (h : s = 1 ∨ s = 2)
    (eq : route s a = route s b) : a = b := by
  unfold route at eq
  apply Fin.ext
  rcases h with rfl|rfl <;> omega

theorem separate (i : Fin 16) (j : Fin 18) :
    j.val < slot i ∧ slot i < 34 := by unfold slot; omega

-- The statement is conditional on distinct physical rows. The two strides
-- have disjoint index ranges for their seven keys, checked below.
def ranges : List (Nat × Nat) :=
  [(0,0),(1,256),(322,576),(577,832),(833,1856),(2048,4095),
   (4096,8191),(8192,10239),(10240,11263),(15872,23327),
   (11520,11751),(11776,12703),(13056,13567)]
def rangesAt (s : Nat) := (List.range 7).map fun j => ranges[s*j]!
def disjoint (xs : List (Nat × Nat)) :=
  xs.Pairwise fun x y => x.2 < y.1 ∨ y.2 < x.1

theorem dispatch : disjoint (rangesAt 1) ∧ disjoint (rangesAt 2) := by
  unfold disjoint
  decide

-- Sharing row pointers preserves the value read by every residual term.
def project (a : Fin 7 → Fin 16 → Int) (h : Fin 16 → Int) :=
  (List.finRange 7).foldl (fun z b =>
    (List.finRange 16).foldl (fun y i => y + a b i * h i) z) 0

theorem reuse (a : Fin 7 → Fin 16 → Int) (w : Nat → Nat → Int)
    (idx : Nat → Nat) (s : Nat) (h : Fin 16 → Int)
    (layout : ∀ b i, a b i = w (idx (route s b)) (slot i)) :
    project a h = project (fun b i => w (idx (route s b)) (slot i)) h := by
  rw [show a = _ from funext fun b => funext (layout b)]

def errors (shared : Bool) (label base final : Int) :=
  (label - (if shared then final else base), label - final)

theorem sharedError (label base final : Int) :
    (errors true label base final).1 = (errors true label base final).2 := rfl

def price (main packed loader : Nat) := main + packed + loader + 37781 + 4573 + 18249

theorem shorter (m p : Nat) : price m p 1080 + 6 = price m p 1086 := by
  unfold price; omega

end Seven

namespace Seven
def space : List (Nat × Nat × Nat) :=
  [1,2].flatMap fun s => [0,1].flatMap fun f =>
    [512,256,128].map fun d => (s,f,d)

theorem unique : space.length = 12 ∧ space.Nodup := by decide

-- The two traversals only use these ten upstream indices. Values are
-- bounded by the byte, 15-bit predictor and history field widths.
theorem bounds (ord pre h miss file conf : Nat)
    (ho : ord < 256) (hp : 1 ≤ pre ∧ pre < 256)
    (hc : conf ≤ 27) :
    1+ord < 321 ∧ 322 ≤ 321+pre ∧ 321+pre ≤ 576 ∧
    577+h%256 ≤ 832 ∧ 833+(ord%16)*64+miss%64 ≤ 1856 ∧
    2048+pre*8+ord%8 ≤ 4095 ∧ 4096+pre*16+file%16 ≤ 8191 ∧
    10240+h%1024 ≤ 11263 ∧ 11520+conf*8+ord%8 ≤ 11751 ∧
    13056+(h%32)*16+ord%16 ≤ 13567 := by omega

end Seven
