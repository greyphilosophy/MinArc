import Std

namespace MinArc.Spectral

-- Six columns of the actual fixed-point output layer over one common period.
def cosine (k : Nat) : Int :=
  ([8,7,6,3,0,-3,-6,-7,-8,-7,-6,-3,0,3,6,7] : List Int)[k%16]!

def basis (j : Fin 6) (t : Nat) :=
  cosine (t * 2^(2-j.val/2) + j.val%2*4)

def inner (x y : Nat → Int) :=
  ((List.range 16).map fun t => x t * y t).sum

set_option maxHeartbeats 4000000 in
theorem gram : ∀ i j : Fin 6, inner (basis i) (basis j) =
    if i = j then ([512,512,544,544,504,504] : List Int)[i.val]! else 0 := by
  decide +kernel

-- Decompose a superposition by its response on a probe column.
theorem linear (ts : List Nat) (a : Int) (x y z : Nat → Int) :
    (ts.map fun t => (a*x t + y t)*z t).sum =
    a*(ts.map fun t => x t*z t).sum + (ts.map fun t => y t*z t).sum := by
  induction ts with
  | nil => simp
  | cons t ts ih =>
    simp only [List.map_cons,List.sum_cons,ih]
    simp only [Int.add_mul,Int.mul_add,Int.mul_assoc]
    omega

theorem decomposition (i j : Fin 6) (a : Int) (y : Nat → Int) :
    inner (fun t => a*basis i t+y t) (basis j) =
    a*inner (basis i) (basis j) + inner y (basis j) :=
  linear _ _ _ _ _

theorem resonance (i : Fin 6) (gain : Int) (y : Nat → Int)
    (h : inner y (basis i) = 0) :
    inner (fun t => gain*basis i t+y t) (basis i) =
    gain*([512,512,544,544,504,504] : List Int)[i.val]! := by
  rw [decomposition,gram,if_pos rfl,h,Int.add_zero]

-- Squared error improves precisely when the signed correction pays its energy.
theorem superposition (e a b : Int) :
    (e-(a+b))*(e-(a+b)) < e*e ↔
    (a+b)*(a+b) < e*(a+b)+(a+b)*e := by
  simp only [Int.sub_mul, Int.mul_sub]
  omega

theorem interference (a b : Int) :
    (a+b)*(a+b) < a*a+b*b ↔ a*b < 0 := by
  rw [Int.add_mul,Int.mul_add,Int.mul_add,Int.mul_comm b a]
  omega

-- C++ signed integer division truncates toward zero.
def damp (w : Int) := w - w.tdiv 2048
theorem damping (w : Int) :
    (0 ≤ w → 0 ≤ damp w ∧ damp w ≤ w) ∧
    (w ≤ 0 → w ≤ damp w ∧ damp w ≤ 0) := by
  unfold damp
  cases w <;> simp [Int.tdiv] <;> omega

def clip (x : Int) := max (-8192) (min 8192 x)
def update (w residual feature : Int) :=
  clip (damp w + (residual*feature).tdiv 4096)

-- Shared residual feedback couples both modes before rounding and saturation.
theorem coupling (e a b x : Int) :
    (e-(a+b))*x = (e-a)*x-b*x := by
  simp only [Int.sub_mul,Int.add_mul]
  omega

theorem bounded (w e f : Int) :
    -8192 ≤ update w e f ∧ update w e f ≤ 8192 := by
  unfold update clip
  omega

theorem energy (ws : List Int) (h : ∀ w ∈ ws, -8192 ≤ w ∧ w ≤ 8192) :
    (ws.map fun w => w*w).sum ≤ (ws.length : Int)*67108864 := by
  induction ws with
  | nil => simp
  | cons w ws ih =>
    have b := h w (by simp)
    have p := Int.mul_nonneg (show 0 ≤ 8192-w by omega) (show 0 ≤ 8192+w by omega)
    rw [Int.sub_mul, Int.mul_add, Int.mul_add, Int.mul_comm w 8192] at p
    have k := ih (fun v hv => h v (List.mem_cons_of_mem _ hv))
    simp only [List.map_cons,List.sum_cons,List.length_cons,Int.natCast_add,Int.natCast_one]
    omega

structure Price where
  reader : Nat
  header : Nat
  selector : Nat
  stream : Nat
  deriving DecidableEq

def total (p : Price) := p.reader+p.header+p.selector+p.stream

def certified (p : Price) (xs : List Price) : Bool :=
  xs.any (fun x => total x == total p) && xs.all (fun x => total p ≤ total x)

theorem minimum (p : Price) (xs : List Price) (h : certified p xs = true) :
    (∃ x ∈ xs, total x = total p) ∧ ∀ x ∈ xs, total p ≤ total x := by
  simpa [certified,List.any_eq_true,List.all_eq_true] using h

end MinArc.Spectral

namespace MinArc.Spectral

-- On a complete period, an independent second mode contributes no
-- projection onto the first. No independence of the data is assumed.
theorem isolation (i j : Fin 6) (h : j ≠ i) (a b : Int) (y : Nat → Int) :
    inner (fun t => a*basis i t+(b*basis j t+y t)) (basis i) =
    inner (fun t => a*basis i t+y t) (basis i) := by
  rw [decomposition, decomposition j, gram j i, if_neg h, Int.mul_zero,
      Int.zero_add, decomposition]

-- Worst-case fixed-point dot magnitude of the three oscillator pairs.
theorem readoutBound (terms : List Int) (len : terms.length ≤ 6)
    (h : ∀ x ∈ terms, -65536 ≤ x ∧ x ≤ 65536) :
    -393216 ≤ terms.sum ∧ terms.sum ≤ 393216 := by
  have aux : ∀ xs : List Int, (∀ x ∈ xs, -65536 ≤ x ∧ x ≤ 65536) →
      -(xs.length : Int)*65536 ≤ xs.sum ∧ xs.sum ≤ (xs.length : Int)*65536 := by
    intro xs
    induction xs with
    | nil => simp
    | cons x xs ih =>
      intro hx
      have a := hx x (by simp)
      have b := ih (fun v hv => hx v (List.mem_cons_of_mem _ hv))
      simp only [List.sum_cons,List.length_cons,Int.natCast_add,Int.natCast_one]
      omega
  have b := aux terms h
  omega

end MinArc.Spectral
