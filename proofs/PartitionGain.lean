import Std
namespace PartitionGain

-- All costs in bits. Include any differential reader cost in the overhead.
theorem breakEven (a b c d extra : Nat)
    (left : a ≤ c) (right : d ≤ b) :
    a + d + extra < min (a + b) (c + d) ↔ extra < min (c - a) (b - d) := by
  omega

-- A frame contains exactly 32 ternary symbols. The permitted cut is 16.
-- Both formats share a reader. The global format pays one model bit.
-- The split format pays a mode bit and two independent model bits.
inductive Sym where | a | b | c
open Sym

def enc (m : Bool) : List Sym → List Bool
  | [] => []
  | a :: xs => (if m then [true,false] else [false]) ++ enc m xs
  | b :: xs => (if m then [false] else [true,false]) ++ enc m xs
  | c :: xs => [true,true] ++ enc m xs

def dec (m : Bool) : List Bool → List Sym
  | false :: xs => (if m then b else a) :: dec m xs
  | true :: false :: xs => (if m then a else b) :: dec m xs
  | true :: true :: xs => c :: dec m xs
  | _ => []

theorem inverse (m : Bool) (xs : List Sym) : dec m (enc m xs) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => cases x <;> cases m <;> simp [enc, dec, ih]

def sample := List.replicate 16 a ++ List.replicate 16 b
def globalBits (m : Bool) := m :: enc m sample
def splitBits := [true,false,true] ++ enc false (sample.take 16) ++ enc true (sample.drop 16)

-- Read the first 16 codewords, regardless of their bit lengths.
def takeWords : Nat → List Bool → List Bool × List Bool
  | n+1, false :: xs =>
    let r := takeWords n xs
    (false :: r.1, r.2)
  | n+1, true :: y :: xs =>
    let r := takeWords n xs
    (true :: y :: r.1, r.2)
  | _, xs => ([], xs)

def readFrame : List Bool → List Sym
  | true :: m :: k :: xs =>
    let r := takeWords 16 xs
    dec m r.1 ++ dec k r.2
  | false :: m :: xs => dec m xs
  | _ => []

theorem witness :
    readFrame splitBits = sample ∧ splitBits.length = 35 ∧
    ∀ m : Bool, dec m (globalBits m).tail = sample ∧ (globalBits m).length = 49 := by
  refine ⟨rfl, rfl, ?_⟩
  intro m
  cases m <;> exact ⟨rfl, rfl⟩

-- Both menus emit the same packet format, requiring no menu selector.
theorem preserve (legacy discovered : Nat) :
    min legacy discovered ≤ legacy := Nat.min_le_left _ _

-- A shortest-path certificate for either finite menu. Edges include headers.
-- The caller must check every permitted edge and exhibit an attaining path.
inductive Path (edge : Nat → Nat → Nat → Prop) : Nat → Nat → Nat → Prop
  | empty (i) : Path edge i i 0
  | step {i j k w t} : edge i j w → Path edge j k t → Path edge i k (w + t)

theorem lower {edge : Nat → Nat → Nat → Prop} (price : Nat → Nat)
    (check : ∀ i j w, edge i j w → price j ≤ price i + w)
    {i j cost} (p : Path edge i j cost) : price j ≤ price i + cost := by
  induction p with
  | empty => simp
  | step h _ ih =>
    have bound := check _ _ _ h
    omega

theorem optimal {edge : Nat → Nat → Nat → Prop} (price : Nat → Nat)
    (check : ∀ i j w, edge i j w → price j ≤ price i + w)
    (zero : price 0 = 0) {last : Nat}
    (hit : Path edge 0 last (price last)) :
    ∃ best, Path edge 0 last best ∧ ∀ cost, Path edge 0 last cost → best ≤ cost := by
  refine ⟨price last, hit, ?_⟩
  intro cost p
  simpa [zero] using lower price check p

-- A split with three children can use a nested branch whose extra charge
-- is zero. The children already include their own record headers.
inductive Menu where
  | leaf (bytes : Nat)
  | branch (whole extra : Nat) (left right : Menu)

def best : Menu → Nat
  | .leaf n => n
  | .branch n h l r => min n (h + best l + best r)

inductive Feasible : Menu → Nat → Prop where
  | leaf (n) : Feasible (.leaf n) n
  | whole (n h l r) : Feasible (.branch n h l r) n
  | split {n h l r a b} : Feasible l a → Feasible r b →
      Feasible (.branch n h l r) (h + a + b)

theorem attainable (m : Menu) : Feasible m (best m) := by
  induction m with
  | leaf n => exact .leaf n
  | branch n h l r il ir =>
    simp only [best]
    by_cases e : n ≤ h + best l + best r
    · rw [Nat.min_eq_left e]
      exact .whole _ _ _ _
    · rw [Nat.min_eq_right (Nat.le_of_not_le e)]
      exact .split il ir

theorem minimal {m : Menu} {n : Nat} (p : Feasible m n) : best m ≤ n := by
  induction p with
  | leaf => exact Nat.le_refl _
  | whole => exact Nat.min_le_left _ _
  | split _ _ il ir => simp only [best]; omega

-- The schedule names the original destination for every stored block.
theorem scatterGather {α : Type} (blocks : Fin 16 → α)
    (schedule inverseSchedule : Fin 16 → Fin 16)
    (valid : ∀ i, schedule (inverseSchedule i) = i) :
    (fun i => (blocks ∘ schedule) (inverseSchedule i)) = blocks := by
  funext i
  simp [valid]

-- Scores only propose permutations. A schedule is charged even if the
-- identity order is selected for some pages in the grouped reader.
def elfCost (reader pages payload : Nat) : Nat :=
  176 + 8 + reader + (4 + 8 * pages) + payload

theorem groupedBreakEven (oldReader newReader pages oldPayload newPayload : Nat) :
    elfCost newReader pages newPayload < 176 + 8 + oldReader + oldPayload ↔
    newReader + 4 + 8 * pages + newPayload < oldReader + oldPayload := by
  unfold elfCost
  omega

-- This holds for any predictor ranking, including a poor one.
theorem extendMenu (old byte predictor : Nat) :
    min (min old byte) predictor ≤ min old byte := Nat.min_le_left _ _

-- Complete measured x86-64 menu in evidence/predictor-elf.json. No short
-- period was applicable. These are measurements, not an ELF semantics proof.
def measured : List Nat :=
  [3141863, 176 + 8 + 1603 + 1020745, elfCost 1907 48 1020019,
   elfCost 1907 48 1019598]

theorem measuredMinimum :
    1022077 ∈ measured ∧ ∀ cost ∈ measured, 1022077 ≤ cost := by
  decide

end PartitionGain
