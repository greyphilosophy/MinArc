import proofs.Network

/-! Reference bitcode for exhaustive coverage, not a proposed ELF format.
A zero is a leaf. A one joins the following two trees. Canonical encodings
can be concatenated without separators. No fixed vocabulary of architectures.
-/
namespace MinArc.Network.Code
open Term

inductive Tree where
  | z
  | node (a b : Tree)
  deriving DecidableEq, Repr
open Tree

def bits : Tree → List Bool
  | z => [false]
  | node a b => true :: (bits a ++ bits b)

def push : Bool → List Tree → List Tree
  | false, s => z :: s
  | true, a :: b :: s => node a b :: s
  | true, _ => []

theorem parse (t : Tree) (s : List Tree) :
    (bits t).foldr push s = t :: s := by
  induction t generalizing s with
  | z => rfl
  | node a b ha hb => simp [bits, List.foldr_append, ha, hb, push]

theorem prefixFree (t u : Tree) (tail : List Bool)
    (h : bits t ++ tail = bits u) : t = u ∧ tail = [] := by
  have eq := congrArg (List.foldr push []) h
  simp [List.foldr_append, parse] at eq
  obtain ⟨eq, _⟩ := eq
  subst u
  simpa using h

def num : Nat → Tree
  | 0 => z
  | n+1 => node z (num n)

def nat : Tree → Nat
  | z => 0
  | node _ t => nat t + 1

@[simp] theorem roundNat (n : Nat) : nat (num n) = n := by
  induction n <;> simp_all [nat, num]

def opCode : Op → Tree
  | .add => z
  | .mul => node z z
  | .sub => node z (node z z)
  | .div => node (node z z) z

def opRead : Tree → Op
  | z => .add
  | node z z => .mul
  | node z _ => .sub
  | node _ _ => .div

@[simp] theorem roundOp (o : Op) : opRead (opCode o) = o := by cases o <;> rfl

def term : Term → Tree
  | lit (.ofNat n) => node z (num n)
  | lit (.negSucc n) => node (node z z) (num n)
  | slot n => node (node z (node z z)) (num n)
  | relu a => node (node (node z z) z) (term a)
  | pair op a b => node (node (node z z) (node z (opCode op))) (node (term a) (term b))

def readTerm : Tree → Term
  | node z t => lit (.ofNat (nat t))
  | node (node z z) t => lit (.negSucc (nat t))
  | node (node z (node z z)) t => slot (nat t)
  | node (node (node z z) z) t => relu (readTerm t)
  | node (node (node z z) (node z o)) (node a b) => pair (opRead o) (readTerm a) (readTerm b)
  | _ => lit 0

@[simp] theorem roundTerm (t : Term) : readTerm (term t) = t := by
  induction t with
  | lit v => cases v <;> simp [term, readTerm]
  | slot _ => simp [term, readTerm]
  | relu _ ih => simp [term, readTerm, ih]
  | pair _ _ _ ha hb => simp [term, readTerm, ha, hb]

def many {A : Type} (f : A → Tree) : List A → Tree
  | [] => z
  | a :: xs => node (f a) (many f xs)

def unpack {A : Type} (f : Tree → A) : Tree → List A
  | z => []
  | node a t => f a :: unpack f t

@[simp] theorem roundMany {A : Type} (f : A → Tree) (g : Tree → A)
    (h : ∀ a, g (f a) = a) (xs : List A) : unpack g (many f xs) = xs := by
  induction xs <;> simp_all [unpack, many]

def net (n : Net) :=
  node (many term n.hidden) (node (many term n.heads) (node (term n.mixer) (many term n.learn)))

def readNet : Tree → Net
  | node h (node p (node m u)) =>
    ⟨unpack readTerm h, unpack readTerm p, readTerm m, unpack readTerm u⟩
  | _ => ⟨[], [], lit 0, []⟩

@[simp] theorem roundNet (n : Net) : readNet (net n) = n := by
  simp [net, readNet, roundMany term readTerm roundTerm]

-- Reject noncanonical inputs, including underflow in the stack parser.
def decode (bs : List Bool) : Option Net :=
  let n := readNet ((bs.foldr push []).headD z)
  if bits (net n) = bs then some n else none

theorem roundBits (n : Net) : decode (bits (net n)) = some n := by
  simp [decode, parse]

def strings : Nat → List (List Bool)
  | 0 => [[]]
  | n+1 =>
    let xs := strings n
    ([] :: xs.map (false :: ·)) ++ xs.map (true :: ·)

theorem bounded (xs : List Bool) (n : Nat) :
    xs ∈ strings n ↔ xs.length ≤ n := by
  induction n generalizing xs with
  | zero => simp [strings]
  | succ n ih =>
    cases xs with
    | nil => simp [strings]
    | cons b xs => cases b <;> simp [strings, ih]

def enumerate (budget : Nat) := (strings budget).filterMap decode

theorem exactSearch (n : Net) (budget : Nat) :
    n ∈ enumerate budget ↔ (bits (net n)).length ≤ budget := by
  rw [enumerate, List.mem_filterMap]
  constructor
  · rintro ⟨bs, h, d⟩
    unfold decode at d
    dsimp only at d
    split at d
    · rename_i eq
      rw [← Option.some.inj d, eq]
      exact (bounded _ _).mp h
    · contradiction
  · intro h
    exact ⟨_, (bounded _ _).mpr h, roundBits n⟩

theorem reachable {n : Nat} (m : Machine n) :
    ∃ budget, compile m ∈ enumerate budget :=
  ⟨_, (exactSearch _ _).mpr (Nat.le_refl _)⟩

end MinArc.Network.Code
