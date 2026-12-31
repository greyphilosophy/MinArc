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

end PartitionGain
