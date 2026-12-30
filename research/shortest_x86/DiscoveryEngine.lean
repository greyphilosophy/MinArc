import Std

namespace DiscoveryEngine

-- The teacher encodes one of 4096 levels. Only the minority side is binned.
def rare (p : Nat) := if p ≥ 2048 then 4095 - p else p

theorem minority (p : Nat) : 1 ≤ rare p + 1 ∧ rare p + 1 ≤ 2048 := by
  unfold rare
  split <;> omega

-- The four laws choose a Boolean tag (including the constant false law).
-- lg is the exponent of q. The lower power-of-two bound alone suffices.
def bucket (lg : Nat) (tag : Bool) := lg + if tag then 16 else 0

theorem bankBounds (p lg order file fails : Nat) (tag : Bool)
    (power : 2 ^ lg ≤ rare p + 1) :
    let b := bucket lg tag
    b < 32 ∧
    11520 + b*8 + order%8 < 11776 ∧
    11776 + b*32 + fails%32 < 12800 ∧
    12800 + b*8 + file%8 < 13056 := by
  have small : lg < 12 := by
    apply Nat.lt_of_not_ge
    intro h
    have high : 4096 ≤ 2^lg := Nat.pow_le_pow_right (by decide : 0 < 2) h
    have := (minority p).2
    omega
  unfold bucket
  cases tag <;> simp <;> omega

theorem distinct (a b : Nat) (ha : a < 12) (hb : b < 12) (x y : Bool) :
    bucket a x = bucket b y ↔ a = b ∧ x = y := by
  cases x <;> cases y <;> simp [bucket] <;> omega

theorem featureRead (k : Nat) (h : k < 14) : (if k ≤ 5 then k else k+2) < 16 := by
  split <;> omega

def calibrate (q : Nat) := if q < 8 then q + q/4 else q

theorem exactlyFour (q : Nat) :
    calibrate q = if 4 ≤ q ∧ q ≤ 7 then q+1 else q := by
  unfold calibrate
  split <;> split <;> omega

-- Applying a common loader-width schedule to every measured payload.
-- The measured packet includes all bytes except executable instructions.
def Cost (packets widths : List Nat) (n : Nat) :=
  ∃ p ∈ packets, ∃ w ∈ widths, p + w = n

def Least (xs : List Nat) (x : Nat) := x ∈ xs ∧ ∀ y ∈ xs, x ≤ y

theorem product (packets widths : List Nat) (p w : Nat)
    (hp : Least packets p) (hw : Least widths w) :
    Cost packets widths (p+w) ∧ ∀ n, Cost packets widths n → p+w ≤ n := by
  refine ⟨⟨p,hp.1,w,hw.1,rfl⟩,?_⟩
  rintro _ ⟨q,hq,v,hv,rfl⟩
  exact Nat.add_le_add (hp.2 q hq) (hw.2 v hv)

end DiscoveryEngine
