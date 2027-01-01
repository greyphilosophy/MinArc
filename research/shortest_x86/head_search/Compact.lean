import Std

namespace MinArc.Long20

-- The previous decoder kept a second 32-bit outcome history. Both
-- registers see the same sequence, including implied object bits.
def advance (h : Nat) (b : Bool) := (2*h + b.toNat) % 2^32
theorem reuse (bits : List Bool) (a b : Nat) (same : a = b) :
    bits.foldl advance a = bits.foldl advance b := by rw [same]

-- The high product bits disappear even after unsigned 32-bit wrap.
theorem compactIndex (h band : Nat) :
    (h ^^^ ((band * 2 * 0x9e3779b9) % 2^32)) % 2^20 =
    (h ^^^ ((band * 0xef372) % 2^32)) % 2^20 := by
  rw [Nat.xor_mod_two_pow, Nat.xor_mod_two_pow]
  have hd : (2:Nat)^20 ∣ 2^32 := by decide
  rw [Nat.mod_mod_of_dvd _ hd, Nat.mod_mod_of_dvd _ hd, Nat.mul_assoc]
  rw [← Nat.mul_mod_mod band (2*0x9e3779b9) (2^20)]

def next (e p y : Int) := e + (y*32768 - p - e.tdiv 64)

theorem bounded (e p y : Int) (state : -2097215 ≤ e ∧ e ≤ 2097215)
    (prob : 0 ≤ p ∧ p ≤ 32767) (bit : y = 0 ∨ y = 1) :
    -2097215 ≤ next e p y ∧ next e p y ≤ 2097215 := by
  unfold next
  rw [Int.tdiv_eq_ediv, show (64 : Int).sign = 1 by decide]
  split <;> omega

theorem correction (e p : Int) (state : -2097215 ≤ e ∧ e ≤ 2097215)
    (prob : 0 ≤ p ∧ p ≤ 32767) :
    let m := min p (32767-p)
    let v := e.tdiv 64 * m;
    -2147483648 ≤ v ∧ v ≤ 2147483647 ∧
    0 ≤ p + v.tdiv 65536 ∧ p + v.tdiv 65536 ≤ 32767 := by
  let m := min p (32767-p)
  have hm : 0 ≤ m ∧ m ≤ 16383 ∧ m ≤ p ∧ m ≤ 32767-p := by unfold m; omega
  have hd : -32768 ≤ e.tdiv 64 ∧ e.tdiv 64 ≤ 32768 := by
    rw [Int.tdiv_eq_ediv, show (64 : Int).sign = 1 by decide]
    split <;> omega
  have lo := Int.mul_le_mul_of_nonneg_right hd.1 hm.1
  have hi := Int.mul_le_mul_of_nonneg_right hd.2 hm.1
  let v := e.tdiv 64 * m
  change -2147483648 ≤ v ∧ v ≤ 2147483647 ∧
    0 ≤ p + v.tdiv 65536 ∧ p + v.tdiv 65536 ≤ 32767
  rw [Int.tdiv_eq_ediv (a := v), show (65536 : Int).sign = 1 by decide]
  split <;> omega

-- One head per history key and one generalist. Each residual stage
-- adds its own logit to the preceding partial sum.
def accepts (h : Fin 4) (key : Fin 3) := h.val = key.val ∨ h.val = 3
theorem specialist (key : Fin 3) :
    accepts ⟨key.val, by omega⟩ key ∧ accepts ⟨3, by decide⟩ key :=
  ⟨Or.inl rfl, Or.inr rfl⟩

def stages (a b c d : Int) := [a, a+b, a+b+c, a+b+c+d]
theorem finalResidual (a b c d target : Int) :
    target - (stages a b c d)[3]! = target-a-b-c-d := by
  simp [stages]
  omega

def partner (slot : Nat) := if slot ≤ 11000 then slot+11000 else slot-11000
theorem paired (slot : Nat) (lo : 1 ≤ slot) (hi : slot ≤ 22000) :
    1 ≤ partner slot ∧ partner slot ≤ 22000 ∧
    partner (partner slot) = slot ∧ partner slot ≠ slot := by
  unfold partner
  split <;> split <;> omega

end MinArc.Long20

namespace MinArc.Long20

-- Each entry includes one reader and the first 4800 bytes of GEO.
def packed : List Nat := [14837, 14833, 14855, 14848, 14837, 14832, 14855, 14847, 14837, 14833, 14855, 14848, 14837, 14832, 14855, 14847, 14866, 14867, 14850, 14842, 14866, 14867, 14850, 14842, 14866, 14867, 14850, 14842, 14866, 14867, 14850, 14842]
def full (reader : Nat) := 492914 + reader + (37467 + 4573 + 18249 + 1080)
def prices := packed.map full

theorem minimum :
    prices.length = 32 ∧ prices.min? = some 569115 ∧
    569167 - 569115 ≥ 29 ∧ 569139 - 569115 = 24 := by decide

theorem win (main reader : Nat) :
    main + reader + 61369 < 569115 ↔ main + reader ≤ 507745 := by omega

-- Four heads, each with 512 lanes. A raw or corrected stream for
-- each combination of vocabulary, specialist keys and residual training.
def alternatives := [4096,22000].flatMap fun v =>
  [false,true].flatMap fun s => [false,true].flatMap fun r =>
    [false,true].map fun c => (v,s,r,c)

theorem grid : alternatives.length = 16 ∧ alternatives.Nodup ∧
    (22000,true,true,true) ∈ alternatives := by decide

end MinArc.Long20
