import Std

namespace Port

-- Ideal arithmetic contracts. Rounding and executable behavior are measured.
def gated (g h v : Nat) := (g*h+(256-g)*v)/256

theorem bounded (g h v : Nat) (hg : g ≤ 256) (hh : h ≤ 256) (hv : v ≤ 256) :
    gated g h v ≤ 256 := by
  have := Nat.mul_le_mul_left g hh
  have := Nat.mul_le_mul_left (256-g) hv
  unfold gated
  omega

def average (old new : Int) := (15*old+new)/16

theorem between (old new : Int) :
    min old new ≤ average old new ∧ average old new ≤ max old new := by
  unfold average
  omega

theorem earlier (j width : Nat) (hw : 1 < width) (hj : width < j) :
    j-width+1 < j ∧ j-width-1 < j ∧ j-1 < j := by omega

def agreement (s t : Int) := max 0 (s+t)

theorem silence (s : Int) : agreement s (-s) = 0 := by
  unfold agreement
  omega

-- Bits 0 and 1 choose the main forecast. Bit 2 chooses the raster stream.
theorem factor (m : Nat) (h : m < 8) :
    m % 4 < 4 ∧ m / 4 < 2 ∧ m % 4 + 4*(m/4) = m := by omega

structure Price where
  mask : Nat
  columns : Bool
  main : Nat
  packed : Nat
  raster : Nat

def total (x : Price) :=
  x.main + x.packed + (42267-4800) + 4573 + (x.raster-4) + 1080

def certified (xs : List Price) (n : Nat) :=
  (xs.map fun x => (x.mask,x.columns)) ==
    ((List.range 8).flatMap fun k => [(k,true),(k,false)]) &&
  xs.any (fun x => total x == n) &&
  xs.all (fun x => decide (n ≤ total x))

theorem sound (xs : List Price) (n : Nat) (h : certified xs n = true) :
    (∃ x ∈ xs, total x = n) ∧ (∀ x ∈ xs, n ≤ total x) := by
  simp [certified] at h
  exact ⟨h.1.2,h.2⟩
end Port

def measured : List Port.Price := [
  ⟨0,true,493831,14432,18253⟩,
  ⟨0,false,493831,14447,18253⟩,
  ⟨1,true,493838,14627,18253⟩,
  ⟨1,false,493838,14634,18253⟩,
  ⟨2,true,493830,14472,18253⟩,
  ⟨2,false,493830,14475,18253⟩,
  ⟨3,true,493838,14658,18253⟩,
  ⟨3,false,493838,14664,18253⟩,
  ⟨4,true,493831,14619,18349⟩,
  ⟨4,false,493831,14624,18349⟩,
  ⟨5,true,493838,14802,18349⟩,
  ⟨5,false,493838,14775,18349⟩,
  ⟨6,true,493830,14665,18349⟩,
  ⟨6,false,493830,14627,18349⟩,
  ⟨7,true,493838,14822,18349⟩,
  ⟨7,false,493838,14843,18349⟩]

example : Port.certified measured 569632 = true := by decide
