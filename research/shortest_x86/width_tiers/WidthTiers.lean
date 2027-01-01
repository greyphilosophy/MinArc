import Std
namespace WidthTiers

-- A new slot starts at the old count. A replacement takes the victim's
-- old rank. In either case the touched slot moves to the front.
def move (pivot r : Nat) :=
  if r = pivot then 0 else if r < pivot then r+1 else r

theorem inRange (p r n : Nat) (hp : p < n) (hr : r < n) : move p r < n := by
  unfold move
  repeat' first | split | omega

theorem distinct (p a b : Nat) (h : a ≠ b) : move p a ≠ move p b := by
  simp only [move]
  repeat' first | split | omega

theorem inserted (n r : Nat) (hr : r < n) :
    move n n = 0 ∧ move n r = r+1 ∧ move n r < n+1 := by
  simp [move,hr,Nat.ne_of_lt hr]

def tier (r : Nat) := (if r ≥ 128 then 1 else 0) + (if r ≥ 1152 then 1 else 0)
def index (r age uses : Nat) := 1024 * tier r + 32 * age + uses

-- Age and use classes are bit lengths, bounded by 19 on this trace.
theorem bounded (r a u : Nat) (ha : a ≤ 19) (hu : u ≤ 19) (pos : 0 < u) :
    0 < index r a u ∧ index r a u < 3072 := by
  unfold index tier
  repeat' first | split | omega

theorem classes (r s a b u v : Nat) (ha : a ≤ 19) (hb : b ≤ 19)
    (hu : u ≤ 19) (hv : v ≤ 19) :
    index r a u = index s b v ↔ tier r = tier s ∧ a = b ∧ u = v := by
  unfold index
  omega

-- Restriction to one tier-independent bias vector is a subfamily.
-- This does not assert dominance after online updates or packing.
theorem share (f : Nat → Int) (r a u : Nat) (ha : a ≤ 19) (hu : u ≤ 19) :
    f (index r a u % 1024) = f (32*a+u) := by
  congr 1
  unfold index
  omega

-- Raw float array footprint, excluding metadata and other state.
def weights (w : Nat) := (131328 + 256 + 3*8192 + 4097) * w * 4
theorem widening (w d : Nat) : weights (w+d) = weights w + 641028*d := by
  unfold weights
  omega

def price (main packed : Nat) := main + packed + 61369
theorem threshold (m p m' p' : Nat) :
    price m' p' < price m p ↔ (m : Int) - m' ≥ (p' : Int) - p + 1 := by
  unfold price
  omega

-- On a frozen arithmetic trace this excludes every packed variant
-- respecting the given floor. A different width needs a fresh main.
theorem prune (m floor p incumbent : Nat) (h : floor ≤ p)
    (cut : incumbent ≤ price m floor) : incumbent ≤ price m p := by
  unfold price at *
  omega
end WidthTiers
