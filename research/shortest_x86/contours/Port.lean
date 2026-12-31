import Init

namespace RasterPort

-- A 16-bit window ending just before i - lag, zero padded on the left.
-- The two windows meet at the same boundary.
def lag (stride row : Nat) := stride * row - 13
theorem noLookahead (stride row i : Nat) (hs : 16 ≤ stride) (hr : 1 ≤ row)
    (live : lag stride row + 16 ≤ i) :
    i - lag stride row < i ∧ i - lag stride row - 16 = i - (stride*row + 3) := by
  have := Nat.mul_le_mul_left stride hr
  simp only [Nat.mul_one] at this
  unfold lag at *
  omega

-- Distances before truncation and saturation are encoded in separate nibbles.
def edge (f b : Nat) := f + 16*b
def trajectory (a b c : Nat) := a + 16*b + 256*c
theorem endpoints (f b : Nat) (hf : f ≤ 13) (hb : b ≤ 15) :
    edge f b < 256 ∧ edge f b % 16 = f ∧ edge f b / 16 = b := by
  unfold edge; omega
theorem unpack (a b c : Nat) (ha : a < 16) (hb : b < 16) (hc : c < 16) :
    trajectory a b c < 4096 ∧ trajectory a b c % 16 = a ∧
    trajectory a b c / 16 % 16 = b ∧ trajectory a b c / 256 = c := by
  unfold trajectory; omega

def tilt (j r : Nat) := ((j%3+1)*r)/3
theorem rays : ∀ j : Fin 6, ∀ r : Fin 9,
    4 ≤ 12 - tilt j.val r.val ∧ 12 + tilt j.val r.val ≤ 20 := by decide

def silhouette (k : Nat) (a b : List Bool) := k*5 + (a++b).count true
theorem swapRows (k : Nat) (a b : List Bool) :
    silhouette k a b = silhouette k b a := by
  simp [silhouette, List.count_append, Nat.add_comm (a.count true)]

theorem columns (xs : List Nat) (v : Nat) (bits : ∀ x ∈ xs, x < 2) :
    xs.foldl (fun a x => 2*a+x) v < (v+1)*2^xs.length := by
  induction xs generalizing v with
  | nil => simp
  | cons x xs ih =>
    simp only [List.foldl_cons,List.length_cons,Nat.pow_succ]
    apply Nat.lt_of_lt_of_le (ih _ (fun y hy => bits y (by simp [hy])))
    have h := bits x (by simp)
    have b : 2*v+x+1 ≤ (v+1)*2 := by omega
    exact Nat.le_trans (Nat.mul_le_mul_right (2^xs.length) b)
      (by rw [Nat.mul_assoc, Nat.mul_comm 2]; exact Nat.le_refl _)

def learn (w d : Int) := max (-8192) (min 8192 (w+d))
theorem clip (w d : Int) : -8192 ≤ learn w d ∧ learn w d ≤ 8192 := by
  unfold learn; omega
theorem bounds : 3*4+3*4+6*2+6*2 = 48 ∧ 4*6 = 24 ∧
    28+48+24 = 100 ∧ 24*8192 < (2:Nat)^31 ∧ 128*8192 < (2:Nat)^31 := by decide

-- Four zero bytes on the end of the picture are supplied by the loader.
def price (pic packed : Nat) :=
  1080 + packed + (42267-4800) + 493831 + 4573 + (pic-4)
theorem breaksEven (pic packed : Nat) (hp : 4 ≤ pic) :
    price pic packed < 569632 ↔ pic + packed < 18253 + 14432 := by
  unfold price; omega

end RasterPort

namespace RasterPort

-- Nibble shift, dropping the oldest of three observations.
theorem slide (a b c d : Nat) (hd : d < 16) :
    (16 * trajectory a b c + d) % 4096 = trajectory d a b % 4096 ∧
    ((16 * trajectory a b c + d) % 4096) % 16 = d := by
  unfold trajectory; omega

theorem disjoint (t near : Nat) (ht : t < 4096) (hn : near < 256) :
    256*t+near < 1048576 ∧ (256*t+near)/256 = t := by omega

-- A synchronized bit updates both histories in the same order.
def roll (state : Nat × Nat) (same : Bool) : Nat × Nat :=
  if same then (min 31 (state.1+1),state.2) else (1,state.1)
theorem runBound (s : Nat × Nat) (a : s.1 ≤ 31) (b : s.2 ≤ 31) (same : Bool) :
    (roll s same).1 ≤ 31 ∧ (roll s same).2 ≤ 31 := by
  cases same <;> simp [roll,a,b] <;> omega

-- Unlike a bound over all programs, this certificate can only exclude
-- a reader family if BOTH its stream and packed prefix have lower bounds.
theorem reject (p k pmin kmin : Nat) (t : 4 ≤ p) (a : pmin ≤ p)
    (b : kmin ≤ k) (h : 32685 ≤ pmin + kmin) : 569632 ≤ price p k := by
  unfold price; omega
end RasterPort

namespace RasterPort

def cost (main pic packed : Nat) :=
  1080 + packed + (42267-4800) + main + 4573 + (pic-4)

theorem largeCost (p k : Nat) : cost 493831 p k = price p k := rfl

theorem crossBreakEven (p k : Nat) (h : 4 ≤ p) :
    cost 493761 p k < 569579 ↔ p + k < 18253 + 14449 := by
  unfold cost; omega

theorem slimIndex (j : Nat) (lo : 2 ≤ j) (hi : j < 6) :
    28 ≤ 20 + 4*j ∧ 23 + 4*j < 44 := by omega
end RasterPort
