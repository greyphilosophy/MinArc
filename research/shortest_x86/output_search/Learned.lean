namespace Learned

def valid (x : Nat) := 1 ≤ x ∧ x ≤ 4095

-- Bin midpoint contributes sixteen pseudo-observations.
def member (ones total midpoint : Nat) :=
  min 4095 (max 1 ((ones*4096 + 16*midpoint + total/2)/(total+16)))

def mass (w p q : Nat) := (4096-w)*p + w*q
def mix (w p q : Nat) := (mass w p q + 2048)/4096

-- hit and other are the two joint masses of the observed outcome.
def update (hit other : Nat) :=
  1 + (4094*hit + (hit+other)/2)/(hit+other)

theorem member_safe (a b c : Nat) : valid (member a b c) := by
  unfold valid member
  omega

theorem normalized {w p q : Nat} (hw : valid w) (hp : valid p) (hq : valid q) :
    mass w p q + mass w (4096-p) (4096-q) = 4096*4096 := by
  unfold valid at *
  unfold mass
  rw [Nat.add_add_add_comm, ← Nat.mul_add, ← Nat.mul_add]
  rw [Nat.add_sub_of_le (show p ≤ 4096 by omega),
      Nat.add_sub_of_le (show q ≤ 4096 by omega)]
  omega

theorem lower {w p q : Nat} (hw : valid w) (hp : valid p) (hq : valid q) :
    4096 ≤ mass w p q := by
  have a := Nat.mul_le_mul_left (4096-w) hp.1
  have b := Nat.mul_le_mul_left w hq.1
  simp only [Nat.mul_one] at a b
  unfold mass
  unfold valid at *
  omega

theorem mix_safe {w p q : Nat} (hw : valid w) (hp : valid p) (hq : valid q) :
    valid (mix w p q) := by
  have h := normalized hw hp hq
  have a := lower hw hp hq
  have b := lower (p:=4096-p) (q:=4096-q) hw
    (by unfold valid at *; omega) (by unfold valid at *; omega)
  unfold valid mix
  omega

theorem update_safe (hit other : Nat) (h : 0 < hit+other) :
    valid (update hit other) := by
  have bound : (4094*hit + (hit+other)/2)/(hit+other) < 4095 := by
    apply (Nat.div_lt_iff_lt_mul h).mpr
    omega
  unfold valid update
  generalize (4094*hit + (hit+other)/2)/(hit+other) = n at *
  omega

-- Both joint masses fit a 32-bit sum. The posterior numerator uses 64 bits.
theorem posterior {w p q : Nat} (hw : valid w) (hp : valid p) (hq : valid q) :
    let hit := w*q
    let other := (4096-w)*p
    0 < hit+other ∧ hit+other < 2^32 ∧
      4094*hit+(hit+other)/2 < 2^64 ∧ valid (update hit other) := by
  have h := normalized hw hp hq
  have lo := lower hw hp hq
  unfold mass at h lo
  dsimp only
  refine ⟨by omega, by omega, by omega, update_safe _ _ (by omega)⟩

theorem counts_safe (ones total midpoint : Nat) (a : ones ≤ total)
    (b : total ≤ 1023) (c : midpoint ≤ 4095) :
    ones*4096 + 16*midpoint + total/2 < 2^32 ∧ 0 < total+16 := by omega

theorem halve_safe (a b : Nat) (h : a+b = 1024) : a/2 + b/2 ≤ 512 := by omega

theorem index_safe (p route k : Nat) (hp : valid p) (hr : route < 9) (hk : k < 8) :
    p/32 + 128*route < 1152 ∧ p/32 + 128*route + 1152*k < 9216 := by
  unfold valid at hp
  omega

-- When observed evidence favors the member route, its weight can rise.
example : update (1024*3072) (3072*1024) = 2048 := by decide
example : member 8 8 2048 > member 0 0 2048 := by decide

theorem retain (base gate localOnly both fine : Nat) :
    min base (min gate (min localOnly (min both fine))) ≤ base := Nat.min_le_left _ _

end Learned
