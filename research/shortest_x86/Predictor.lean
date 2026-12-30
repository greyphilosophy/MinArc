import Std

namespace Predictor

abbrev Byte := BitVec 8
abbrev Word := BitVec 32
abbrev Table := Nat → Byte → Word
abbrev Fields := Nat → Byte

inductive Operand where
  | field (index : Fin 254)
  | serial

def token : Operand → Nat
  | .field i => i.val + 1
  | .serial => 255

-- Reference argument list, with the serial supplied at the first use.
def direct (t : Table) (f : Fields) (slot : Nat) (s : Byte) (acc : Word) :
    List Operand → Word × Byte
  | [] => (acc, s)
  | .field i :: xs => direct t f (slot+1) s (acc + t slot (f i.val)) xs
  | .serial :: xs => direct t f (slot+1) (s+1) (acc + t slot s) xs

def run (t : Table) (f : Fields) (slot : Nat) (s : Byte) (acc : Word) :
    List Nat → Word × Byte
  | [] => (acc, s)
  | k :: ks =>
    if k = 0 then (acc, s)
    else if k = 255 then run t f (slot+1) (s+1) (acc + t slot s) ks
    else run t f (slot+1) s (acc + t slot (f (k-1))) ks

theorem compileRow (t : Table) (f : Fields) (slot : Nat) (s : Byte) (acc : Word)
    (xs : List Operand) (pad : Nat) :
    run t f slot s acc (xs.map token ++ List.replicate pad 0) =
    direct t f slot s acc xs := by
  induction xs generalizing slot s acc with
  | nil => cases pad <;> simp [List.replicate, run, direct]
  | cons x xs ih =>
    cases x with
    | serial => simp [token, run, direct, ih]
    | field i =>
      have h : i.val + 1 ≠ 255 := by omega
      simp [token, run, direct, h, ih]

theorem fixedWidth (xs : List Operand) (h : xs.length ≤ 4) :
    (xs.map token ++ List.replicate (4-xs.length) 0).length = 4 := by
  simp
  omega

-- State transitions need not commute. Preserve each schedule independently.
theorem bank {State Action : Type} (op : Fin 12 → Action)
    (apply : State → Action → State) (order : List (Fin 12)) (s : State) :
    (order.map op).foldl apply s = order.foldl (fun a i => apply a (op i)) s := by
  induction order generalizing s with
  | nil => rfl
  | cons i rest ih => exact ih (apply s (op i))

-- Both schedules cover the same twelve banks exactly once.
def predictions : List (Fin 12) := [6,7,0,2,10,11,3,1,8,9,4,5]
def updates : List (Fin 12) := [0,1,3,2,4,5,6,7,8,9,10,11]
theorem coverage : predictions.Nodup ∧ updates.Nodup ∧
    ∀ i : Fin 12, i ∈ predictions ∧ i ∈ updates := by decide

def observation (p y : Nat) := 2*p+y

theorem faithful (p q y z : Nat) (hp : p ≤ 4096) (hq : q ≤ 4096)
    (hy : y ≤ 1) (hz : z ≤ 1)
    (same : observation p y % 65536 = observation q z % 65536) :
    p = q ∧ y = z := by
  unfold observation at same
  omega

structure Decision where
  p : Fin 4097
  y : Fin 2

def record (d : Decision) := observation d.p.val d.y.val % 65536

theorem traceFaithful (a b : List Decision) (h : a.map record = b.map record) :
    a = b := by
  induction a generalizing b with
  | nil => simpa using h.symm
  | cons x xs ih =>
    cases b with
    | nil => simp at h
    | cons y ys =>
      obtain ⟨eq, rest⟩ := List.cons.inj h
      obtain ⟨hp, hy⟩ := faithful x.p.val y.p.val x.y.val y.y.val
        (by omega) (by omega) (by omega) (by omega) eq
      have ep := Fin.ext hp
      have ey := Fin.ext hy
      have he : x = y := by cases x; cases y; simp_all
      rw [he, ih ys rest]

-- The accepted full-image price includes both executable and non-code overhead.
def cheapest (base : Nat) (prices : List Nat) := prices.foldl min base

theorem bound (base : Nat) (prices : List Nat) :
    cheapest base prices ≤ base ∧ ∀ p ∈ prices, cheapest base prices ≤ p := by
  induction prices generalizing base with
  | nil => simp [cheapest]
  | cons a rest ih =>
    obtain ⟨h, hs⟩ := ih (min base a)
    change cheapest (min base a) rest ≤ base ∧ _
    refine ⟨by omega, ?_⟩
    intro p hp
    change cheapest (min base a) rest ≤ p
    rcases List.mem_cons.mp hp with rfl | hm
    · omega
    · exact hs p hm

example : 592292 + 19026 + 3890 + 4448 = 619656 := by decide
end Predictor
