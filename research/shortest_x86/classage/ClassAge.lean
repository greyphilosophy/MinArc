import Init
namespace ClassAge

-- Inputs are bit lengths. Live entries have positive age and use count.
def address (age uses : Nat) (hit : Bool) :=
  1024 * hit.toNat + 32 * age + uses

theorem live (age uses : Nat) (hit : Bool)
    (a : 0 < age) (u : 0 < uses) (ha : age ≤ 31) (hu : uses ≤ 31) :
    0 < address age uses hit ∧ address age uses hit < 2048 := by
  cases hit <;> simp [address] <;> omega

theorem distinct {a b u v : Nat} {h k : Bool}
    (ha : a ≤ 31) (hb : b ≤ 31) (hu : u ≤ 31) (hv : v ≤ 31)
    (same : address a u h = address b v k) :
    a = b ∧ u = v ∧ h = k := by
  cases h <;> cases k <;> simp [address] at * <;> omega

theorem oldAddress (a u : Nat) : address a u false = 32*a + u := by
  simp [address]

def affinity (left stored : Nat) := (left % 64) * 64 + stored % 64

theorem tableBound (left stored : Nat) : affinity left stored < 4096 := by
  unfold affinity
  omega

-- Each completed occurrence carries the predecessor at the time it was
-- observed. A replacement never keeps its evicted word's predecessor.
structure Slot where
  pred : Nat
  count : Nat
  stamp : Nat

def install (s : Slot) (prev time : Nat) (replace : Bool) : Slot :=
  ⟨prev, if replace then 1 else s.count + 1, time + 1⟩

theorem fresh (s t : Slot) (prev time : Nat) :
    install s prev time true = install t prev time true := by
  simp [install]

theorem nonzero (s : Slot) (prev time : Nat) (r : Bool) :
    let w := install s prev time r
    w.pred = prev ∧ 0 < w.count ∧ 0 < (time + 1) + 1 - w.stamp := by
  cases r <;> simp [install] <;> omega

-- Even the bound of one completed word per transformed byte suffices.
theorem bitLengthBound (x : Nat) (pos : 0 < x) (hx : x ≤ 2252813) :
    0 < Nat.log2 x + 1 ∧ Nat.log2 x + 1 ≤ 31 := by
  have h : Nat.log2 x < 31 := (Nat.log2_lt (Nat.ne_of_gt pos)).mpr (by omega)
  omega


-- Split reverses the match bit for live addresses and leaves zero alone.
def swapBank (i : Nat) := if i = 0 then 0 else if i < 1024 then i+1024 else i-1024

theorem swapped (a u : Nat) (h : Bool) (pa : 0 < a)
    (ha : a ≤ 31) (hu : u ≤ 31) :
    swapBank (address a u h) = address a u (!h) := by
  cases h <;> simp [address, swapBank] <;> (repeat' first | split | omega)

theorem unknown : swapBank 0 = 0 := by decide

end ClassAge
