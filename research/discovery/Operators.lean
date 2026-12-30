import Std
namespace Discovery

abbrev B := UInt8
inductive Op where
  | copy
  | diff (a : Nat)
  | diag (a : Nat)
  | sym (a : Nat)
  | sparse (a b : Nat) (plus : Bool)

-- History is newest first. A missing lag reads zero, including at a reset.
def lag (h : List B) (a : Nat) : B := h[a-1]?.getD 0

inductive Mask where
  | sub (p : B)
  | xor (p : B)

def mask (h : List B) : Op → Mask
  | .copy => .sub 0
  | .diff a => .sub (2 * lag h a - lag h (2*a))
  | .diag a => .xor (if h.length &&& a = 0 then 0 else lag h a)
  | .sym a => .xor (lag h a)
  | .sparse a b plus => .sub (if plus then lag h a + lag h b else lag h a - lag h b)

def step (back : Bool) (x : B) : Mask → B
  | .sub p => if back then x+p else x-p
  | .xor p => x ^^^ p

theorem cancel (x : B) (m : Mask) : step true (step false x m) m = x := by
  cases m <;> simp [step] <;> bv_decide

def run (op : Op) (back : Bool) (h : List B) : List B → List B
  | [] => []
  | x::xs =>
    let y := step back x (mask h op)
    y :: run op back ((if back then y else x)::h) xs

theorem recover (op : Op) (xs h : List B) :
    run op true h (run op false h xs) = xs := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [run, cancel, ih]

-- Second differences annihilate an arithmetic progression mod 256.
theorem annihilator (x d : B) : x - (2*(x-d) - (x-d-d)) = 0 := by bv_decide

-- One basis change diagonalizes both complementary projections over F₂.
abbrev Pair := B × B
def basis (p : Pair) : Pair := (p.1, p.1 ^^^ p.2)
def common (p : Pair) : Pair := (p.1, p.1)
def contrast (p : Pair) : Pair := (0, p.1 ^^^ p.2)
theorem diagonal (x y : B) :
    basis (basis (x,y)) = (x,y) ∧
    basis (common (x,y)) = ((basis (x,y)).1, 0) ∧
    basis (contrast (x,y)) = (0, (basis (x,y)).2) := by
  simp [basis, common, contrast]
  bv_decide

theorem symmetric (x y : B) : (x ^^^ y) = 0 ↔ x = y := by bv_decide

theorem sparseRelation (x u v : B) (plus : Bool) :
    (x - (if plus then u+v else u-v) = 0) ↔
    x = (if plus then u+v else u-v) := by cases plus <;> simp <;> bv_decide

-- The same finite selection rule applies to proxy prices and measured prices.
-- Only the latter give a guarantee in bytes.
def pick {α : Type} (cost : α → Nat) (base : α) : List α → α
  | [] => base
  | x::xs =>
    let y := pick cost base xs
    if cost x < cost y then x else y

theorem lowest {α : Type} (cost : α → Nat) (base : α) (xs : List α) :
    cost (pick cost base xs) ≤ cost base ∧
    ∀ x ∈ xs, cost (pick cost base xs) ≤ cost x := by
  induction xs with
  | nil => simp [pick]
  | cons x xs ih =>
    obtain ⟨hb, ht⟩ := ih
    simp only [pick, List.mem_cons]
    split <;> constructor
    · omega
    · intro z hz
      rcases hz with rfl | h
      · exact Nat.le_refl _
      · exact Nat.le_trans (by omega : cost x ≤ cost (pick cost base xs)) (ht z h)
    · exact hb
    · intro z hz
      rcases hz with rfl | h
      · omega
      · exact ht z h

theorem proxyRegret (actual proxy : Nat → Nat) (x y error : Nat)
    (rank : proxy x ≤ proxy y) (a : actual x ≤ proxy x + error)
    (b : proxy y ≤ actual y + error) : actual x ≤ actual y + 2*error := by omega
end Discovery

namespace Discovery
def lags : List Nat := [1,2,3,4,8,16,32,64,80,128]
def menu : List Op :=
  ((lags.filter (· < 128)).map Op.diff) ++
  ((lags.filter (fun a => a &&& (a-1) == 0)).map Op.diag) ++
  (lags.map Op.sym) ++
  (lags.flatMap fun a => lags.flatMap fun b =>
    if a < b then [.sparse a b true, .sparse a b false]
    else if b < a then [.sparse a b false] else [])

set_option maxRecDepth 8000 in
theorem menu_size : menu.length = 162 := by decide

-- Select by any first-stage score, then charge a second score on the shortlist.
def shortlist (ops : List Op) (score : Op → Nat) :=
  (ops.mergeSort fun x y => score x ≤ score y).take 2

def propose (ops : List Op) (screen price : Op → Nat) :=
  pick price Op.copy (shortlist ops screen)

theorem fallback (ops : List Op) (screen price : Op → Nat) :
    price (propose ops screen price) ≤ price .copy :=
  (lowest price .copy (shortlist ops screen)).1

def total (payload blocks reader : Nat) := payload + 3*blocks + reader

theorem breakEven (p q n r s : Nat) :
    total p n r < total q 0 s ↔ p + 3*n + r < q + s := by simp [total]
end Discovery

namespace Discovery
-- Measured sizes are premises supplied by the benchmark.
def calgary : List Nat := [total 656478 192 2592, total 654257 192 2592,
  total 658691 192 2592, total 654257 192 2592, total 658691 192 2592]

theorem calgaryCost : pick id (total 654257 0 2372) calgary = 656629 ∧
    (∀ n ∈ calgary, 656629 < n) := by decide
end Discovery
