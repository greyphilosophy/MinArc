import proofs.NetworkFamilies
import proofs.NetworkMachine

/-!
Every reference packet starts with a mode bit. The streaming mode supports
adaptive graph edits. The variable-time mode charges an explicit binary
clock and runs a network from three zero registers. Silent ticks see false
and cannot inspect the next observation. Both readers are total.
-/
namespace MinArc.Network.Universal
open Code Packet Witness Improve

-- Store fuel as a binary numeral inside the same self-delimiting tree.
def clock : Nat → Tree
  | 0 => .z
  | k+1 => .node (num ((k+1)%2)) (clock ((k+1)/2))
termination_by k => k

def ticks : Tree → Nat
  | .z => 0
  | .node b t => nat b + 2 * ticks t

theorem clockRound (n : Nat) : ticks (clock n) = n := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    cases n with
    | zero => rw [clock, ticks]
    | succ k => rw [clock, ticks, roundNat, ih _ (by omega)]; omega

-- Forward and inverse residual mapping for variable-time networks.
def process (n : Net) (inverse : Bool) :
    Nat → Vec → List Bool → Option (List Bool)
  | _, _, [] => some []
  | 0, _, _::_ => none
  | k+1, s, b::bs =>
    if predict n s = 0 then process n inverse k (update n s false) (b::bs)
    else
      let r := b ^^ decide (0 < predict n s)
      (process n inverse k (update n s (if inverse then r else b)) bs).map (r :: ·)

private theorem presence {A B : Type} (x : Option A) (f : A → B) :
    (x.map f).isSome = x.isSome := by cases x <;> rfl

private theorem mapped {A B : Type} {x : Option A} {f : A → B} {b : B} :
    x.map f = some b ↔ ∃ a, x = some a ∧ f a = b := by cases x <;> simp

theorem inverse (n : Net) (k : Nat) (s : Vec) (xs rs : List Bool)
    (ok : process n false k s xs = some rs) :
    process n true k s rs = some xs := by
  induction k generalizing s xs rs with
  | zero =>
    cases xs with
    | nil => simp [process] at ok; subst rs; rfl
    | cons => simp [process] at ok
  | succ k ih =>
    cases xs with
    | nil => simp [process] at ok; subst rs; rfl
    | cons b bs =>
      rw [process] at ok
      split at ok
      · rename_i silent
        have h := ih _ _ _ ok
        cases rs with
        | nil => simp [process] at h
        | cons => rw [process, if_pos silent]; exact h
      · rename_i active
        simp only [Bool.false_eq_true, ↓reduceIte, mapped] at ok
        obtain ⟨tail, ht, rfl⟩ := ok
        rw [process, if_neg active]
        simp [ih _ _ _ ht]

theorem available (n : Net) (k : Nat) (s : Vec) (xs : List Bool) :
    (process n false k s xs).isSome =
      (Micro.drive (predict n) (update n) k s xs).isSome := by
  induction k generalizing s xs with
  | zero => cases xs <;> rfl
  | succ k ih =>
    cases xs with
    | nil => rfl
    | cons b bs =>
      rw [process, Micro.drive]
      split <;> simp [ih]

def initial : Vec := [0,0,0]

def send (n : Net) (k : Nat) (xs : List Bool) :=
  (process n false k initial xs).map fun rs =>
    true :: (bits (.node (net n) (clock k)) ++ pack rs)

def receive : List Bool → Option (List Bool)
  | [] => none
  | false :: bs => Packet.read bs
  | true :: bs => do
    let (.node a t, tail) ← parseTree bs.length bs | none
    let rs ← unpackBits tail
    process (readNet a) true (ticks t) initial rs

theorem timedRound (n : Net) (k : Nat) (xs bs : List Bool)
    (sent : send n k xs = some bs) : receive bs = some xs := by
  obtain ⟨rs, ok, rfl⟩ := mapped.mp sent
  rw [receive, readPrefix _ _ _ (by simp)]
  simp [clockRound, packRound, inverse _ _ _ _ _ ok]

-- If a counter program can finish from zero, its actual compiled packet
-- exists at that budget and decodes without a separate machine oracle.
theorem executable {n : Nat} (p : Micro.Program (n+1)) (k : Nat) (xs : List Bool)
    (ok : (Micro.run p k ⟨0,0,0⟩ xs).isSome = true) :
    ∃ bs, send (Micro.synth p) k xs = some bs ∧ receive bs = some xs := by
  have h := available (Micro.synth p) k (Micro.state ⟨(0 : Fin (n+1)),0,0⟩) xs
  rw [Micro.simulation] at h
  simp only [presence, ok] at h
  have he : (send (Micro.synth p) k xs).isSome = true := by
    simp only [send, presence]; exact h
  exact ⟨_, (Option.some_get he).symm, timedRound _ _ _ _ (Option.some_get he).symm⟩

def lang : Language (List Bool) (List Bool) := ⟨receive, List.length⟩

def baseline (xs : List Bool) (p : Plan) : Candidate lang xs :=
  ⟨false :: emit p xs, roundTrip p xs⟩

-- Search every accepted bitstream up to a known valid size. This includes
-- both modes and even any noncanonical encodings the reader accepts.
def acceptPacket (xs bs : List Bool) : Option (Candidate lang xs) :=
  if h : lang.read bs = some xs then some ⟨bs,h⟩ else none

def shortest (xs : List Bool) (base : Candidate lang xs) :=
  choose base ((strings (price base)).filterMap (acceptPacket xs))

theorem optimal (xs : List Bool) (base : Candidate lang xs) :
    Optimal lang xs (price (shortest xs base)) := by
  refine ⟨validPrice _, ?_⟩
  rintro _ ⟨bs, ok, rfl⟩
  have best := cheapest base ((strings (price base)).filterMap (acceptPacket xs))
  by_cases h : bs.length ≤ price base
  · exact best.2 ⟨bs,ok⟩ (List.mem_filterMap.mpr
      ⟨bs, (bounded _ _).mpr h, by simp [acceptPacket, ok]⟩)
  · exact Nat.le_trans best.1 (Nat.le_of_not_ge h)

theorem existsOptimal (xs : List Bool) : ∃ k, Optimal lang xs k :=
  ⟨_, optimal xs (baseline xs growing)⟩

end MinArc.Network.Universal
