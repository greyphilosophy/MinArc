import proofs.Mixer
import Gln

namespace Gln.Contexts

-- Radix and kept suffix size in digits. A key is evaluated before coding
-- the next raw byte. Both ends start with previous byte and keys zero.
structure Feature where
  route : Route
  skip : Nat
  bits : Nat
  width : Nat

def features : List Feature := [
  ⟨rename nibble, 0, 4, 6⟩,
  ⟨residual nibble id, 0, 8, 2⟩,
  ⟨residual identity (coeff d2), 0, 4, 4⟩,
  ⟨residual identity (coeff e4), 4, 4, 4⟩,
  ⟨rename frob, 5, 3, 6⟩]

def digit (f : Feature) (b a : B) : Nat :=
  ((f.route.e b a).val / 2^f.skip) % 2^f.bits

def push (f : Feature) (k : Nat) (b a : B) :=
  (k * 2^f.bits + digit f b a) % 2^(f.bits*f.width)

theorem bounded (f : Feature) (k : Nat) (b a : B) :
    push f k b a < 2^(f.bits*f.width) :=
  Nat.mod_lt _ (by apply Nat.pow_pos; decide)

abbrev State := B × Nat

def update (f : Feature) (s : State) (x : B) : State :=
  (x, push f s.2 s.1 x)

def state (f : Feature) (xs : List B) : State :=
  xs.foldl (update f) (0,0)

theorem causal (f : Feature) (past future : List B) :
    state f ((past ++ future).take past.length) = state f past := by
  simp

theorem extension_step (f : Feature) (past : List B) (x : B) :
    state f (past ++ [x]) = update f (state f past) x := by
  simp [state]

-- The score uses the existing log-count difference as its input.
def contribution (w l₁ l₀ : Int) := w * (l₁ - l₀)
def adjust (w err x : Int) : Int :=
  max (-65536) (min 65536 (w + (err*x+8192) / 16384))

theorem clipped (w err x : Int) :
    -65536 ≤ adjust w err x ∧ adjust w err x ≤ 65536 := by
  unfold adjust
  omega

theorem neutral (l₁ l₀ : Int) : contribution 0 l₁ l₀ = 0 := by
  simp [contribution]

open MinArc.Adaptive

def selected (mask : Nat) : List Feature :=
  (features.zipIdx.filter fun (_,i) => mask.testBit i).map Prod.fst

def model (mask : Nat) : Model :=
  { extendKeys := fun old b a =>
      ((selected mask).zipIdx.map fun (f,i) =>
        (push f (old.getD i 0).toNat (byte b.toNat) (byte a.toNat)).toUInt32).toArray }

-- The existing adaptive rank coder uses these same posterior updates.
theorem synced (mask : Nat) (xs : List UInt8) :
    (adaptiveRead (model mask) (8*xs.length)
      (adaptiveRank (model mask) (xs.flatMap bits))).map bytesOf = some xs := by
  rw [← bits_size, synchronized]
  exact congrArg some (bytes_inverse xs)

def probabilitiesFor (mask : Nat) (input : List UInt8) : List Nat := Id.run do
  let mut m := model mask
  let mut qs := #[]
  for b in input do
    for bit in bits b do
      let (q, next) := predict m
      qs := qs.push q
      m := next bit
  return qs.toList

end Gln.Contexts
