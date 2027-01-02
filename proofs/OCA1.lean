import Std

/-! Formal specification of the exact integer arithmetic kernels in `core/online_apm.h` (OCA1):
- `ApmStage` index bounds, interpolation weight bounds, interior probability `[1, 65535]`,
  and packed `uint32_t` update invariant (`1 ≤ p ≤ 65535`, `cnt ≤ 64`)
- `ocaIsqrt` exact floor-sqrt soundness and positivity
- Exact logit-space blend `(3*za + 2*z1 + 2*z2 + z3 + 4) >> 3` (arithmetic shift = `Int.fdiv _ 8`)
- Leaky diagonal Fisher curvature bound (`≤ 2,000,000,000`, no `uint32_t` overflow),
  denominator positivity (`≥ 3,270`), and teacher weight clamping (`[-65536, 65536]`)
- Exact encode/decode lockstep replay synchronization

Pure-kernel Lean 4.19.0 (`Std` only; zero `sorry`, zero `native_decide`).
C++ differential agreement against `core/online_apm.h` is tested by `test_apm.py`.
This verifies the extracted integer kernels, not the full 24-feature hash-table loop
or compiled x86-64 machine code. -/
namespace MinArc.OCA1

def clampNat (x lo hi : Nat) : Nat := max lo (min hi x)
def clampInt (x lo hi : Int) : Int := max lo (min hi x)

/-- Mirrors `ApmStage::predict` indexing and linear interpolation in `core/online_apm.h`. -/
def apmIndexWeight (bins : Nat) (zIdx : Int) : Nat × Nat :=
  let clamped := clampInt (zIdx + 4096) 0 8192
  let x := clamped.toNat * (bins - 1)
  let rawI := x / 8192
  let i := if rawI ≥ bins - 1 then bins - 2 else rawI
  let w := x - i * 8192
  (i, w)

theorem apm_index_in_bounds (bins : Nat) (hb : 2 ≤ bins) (zIdx : Int) :
    (apmIndexWeight bins zIdx).1 + 1 < bins := by
  unfold apmIndexWeight
  dsimp only
  split <;> omega

def apmInterp (p0 p1 w : Nat) : Nat :=
  (p0 * (8192 - w) + p1 * w + 4096) / 8192

theorem apm_interp_interior (p0 p1 w : Nat)
    (hp0_lo : 1 ≤ p0) (hp0_hi : p0 ≤ 65535)
    (hp1_lo : 1 ≤ p1) (hp1_hi : p1 ≤ 65535)
    (hw : w ≤ 8192) :
    1 ≤ apmInterp p0 p1 w ∧ apmInterp p0 p1 w ≤ 65535 := by
  unfold apmInterp
  have hlo0 : 8192 - w ≤ p0 * (8192 - w) :=
    Nat.le_trans (by omega) (Nat.mul_le_mul_right (8192 - w) hp0_lo)
  have hlo1 : w ≤ p1 * w :=
    Nat.le_trans (by omega) (Nat.mul_le_mul_right w hp1_lo)
  have hhi0 : p0 * (8192 - w) ≤ 65535 * (8192 - w) := Nat.mul_le_mul_right _ hp0_hi
  have hhi1 : p1 * w ≤ 65535 * w := Nat.mul_le_mul_right _ hp1_hi
  have hsum : 65535 * (8192 - w) + 65535 * w = 65535 * 8192 := by
    rw [← Nat.mul_add, Nat.sub_add_cancel hw]
  omega

/-- Mirrors `ApmStage::update` for one table entry packed as `(prob, count)`. -/
def apmUpdateCell (pv cnt : Nat) (bit : Bool) : Nat × Nat :=
  let tgt : Int := if bit then 65535 else 0
  let ncnt := if cnt < 64 then cnt + 1 else 64
  let diff := tgt - Int.ofNat pv
  let step := diff.tdiv (Int.ofNat (ncnt + 4))
  let np := clampInt (Int.ofNat pv + step) 1 65535
  (np.toNat, ncnt)

def apmPack (pv cnt : Nat) : Nat := pv + cnt * 65536

theorem apm_update_invariant (pv cnt : Nat) (bit : Bool) (hcnt : cnt ≤ 64) :
    let (np, ncnt) := apmUpdateCell pv cnt bit
    (1 ≤ np ∧ np ≤ 65535) ∧ ncnt ≤ 64 := by
  unfold apmUpdateCell
  dsimp only
  constructor
  · unfold clampInt
    omega
  · split <;> omega

theorem apm_update_packed_fits_u32 (pv cnt : Nat) (bit : Bool) (hcnt : cnt ≤ 64) :
    let (np, ncnt) := apmUpdateCell pv cnt bit
    apmPack np ncnt < 2 ^ 32 := by
  have h := apm_update_invariant pv cnt bit hcnt
  dsimp only at h ⊢
  unfold apmPack
  omega

/-- Pure-kernel binary search for exact integer floor square root `⌊√n⌋`. -/
def isqrtSearch (n lo hi : Nat) : Nat :=
  if hi ≤ lo + 1 then lo
  else
    let mid := (lo + hi) / 2
    if mid * mid ≤ n then isqrtSearch n mid hi else isqrtSearch n lo mid
termination_by hi - lo
decreasing_by
  · omega
  · omega

theorem isqrtSearch_spec (n lo hi : Nat)
    (hlo : lo * lo ≤ n) (hhi : n < hi * hi) :
    isqrtSearch n lo hi * isqrtSearch n lo hi ≤ n ∧
    n < (isqrtSearch n lo hi + 1) * (isqrtSearch n lo hi + 1) := by
  unfold isqrtSearch
  split
  · next hdone =>
    refine ⟨hlo, ?_⟩
    have hle : hi ≤ lo + 1 := hdone
    have hm : hi * hi ≤ (lo + 1) * (lo + 1) := Nat.mul_le_mul hle hle
    omega
  · next hcont =>
    dsimp only
    split
    · next hmid => exact isqrtSearch_spec n ((lo + hi) / 2) hi hmid hhi
    · next hmid => exact isqrtSearch_spec n lo ((lo + hi) / 2) hlo (by omega)
termination_by hi - lo
decreasing_by
  · omega
  · omega

/-- Mirrors `oca_isqrt32` in `core/online_apm.h`: returns `1` for `0` and `⌊√n⌋` for `n ≥ 1`. -/
def ocaIsqrt (n : Nat) : Nat :=
  if n = 0 then 1 else isqrtSearch n 1 (n + 1)

theorem ocaIsqrt_spec (n : Nat) (h : 0 < n) :
    ocaIsqrt n * ocaIsqrt n ≤ n ∧ n < (ocaIsqrt n + 1) * (ocaIsqrt n + 1) := by
  unfold ocaIsqrt
  rw [if_neg (Nat.ne_of_gt h)]
  have hhi : n < (n + 1) * (n + 1) := by
    have : n + 1 ≤ (n + 1) * (n + 1) := Nat.le_mul_of_pos_right (n + 1) (by omega)
    omega
  exact isqrtSearch_spec n 1 (n + 1) (by omega) hhi

theorem ocaIsqrt_ge_of_sq_le (n k : Nat) (hn : 0 < n) (hk : k * k ≤ n) :
    k ≤ ocaIsqrt n := by
  have ⟨_, hlt⟩ := ocaIsqrt_spec n hn
  cases Nat.lt_or_ge (ocaIsqrt n) k with
  | inl hbad =>
    have hge : ocaIsqrt n + 1 ≤ k := by omega
    have hm : (ocaIsqrt n + 1) * (ocaIsqrt n + 1) ≤ k * k := Nat.mul_le_mul hge hge
    omega
  | inr hok => exact hok

theorem ocaIsqrt_pos (n : Nat) : 1 ≤ ocaIsqrt n := by
  by_cases h : n = 0
  · subst n; simp [ocaIsqrt]
  · exact ocaIsqrt_ge_of_sq_le n 1 (Nat.pos_of_ne_zero h) (by omega)

/-- Mirrors the logit-space blend `(3*za + 2*z1 + 2*z2 + z3 + 4) >> 3` in `core/online_apm.h`. -/
def logitMix (za z1 z2 z3 : Int) : Int :=
  (3 * za + 2 * z1 + 2 * z2 + z3 + 4).fdiv 8

def finalProbIndex (za z1 z2 z3 : Int) : Nat :=
  (clampInt (logitMix za z1 z2 z3) (-4096) 4096 + 4096).toNat

theorem finalProbIndex_in_bounds (za z1 z2 z3 : Int) :
    finalProbIndex za z1 z2 z3 ≤ 8192 := by
  unfold finalProbIndex clampInt
  omega

def clampOutProb (p : Nat) : Nat := clampNat p 1 65535

theorem clampOutProb_interior (p : Nat) :
    1 ≤ clampOutProb p ∧ clampOutProb p ≤ 65535 := by
  unfold clampOutProb clampNat
  omega

/-- Mirrors leaky diagonal Fisher curvature update in `core/online_apm.h`. -/
def fisherScale (q : Nat) : Nat :=
  let raw := (q * (65536 - q)) / (2 ^ 18)
  if raw < 128 then 128 else raw

def fisherUpdate (fh q : Nat) (xj : Int) : Nat :=
  let add := (fisherScale q * (xj.natAbs * xj.natAbs)) / 4096
  let cur := fh - fh / 256
  if add ≤ 2000000000 ∧ cur ≤ 2000000000 - add then cur + add else 2000000000

theorem fisherUpdate_bounded (fh q : Nat) (xj : Int) :
    fisherUpdate fh q xj ≤ 2000000000 := by
  unfold fisherUpdate
  dsimp only
  split <;> omega

theorem fisher_add_no_u32_overflow (fh q : Nat) (xj : Int) :
    fisherUpdate fh q xj + 12000 < 2 ^ 32 := by
  have h := fisherUpdate_bounded fh q xj
  omega

theorem fisherDenom_ge (cur : Nat) : 3270 ≤ ocaIsqrt (cur + 12000) * 30 := by
  have hge : 109 ≤ ocaIsqrt (cur + 12000) :=
    ocaIsqrt_ge_of_sq_le (cur + 12000) 109 (by omega) (by omega)
  omega

theorem fisherDenom_pos (cur : Nat) : 0 < ocaIsqrt (cur + 12000) * 30 := by
  have h := fisherDenom_ge cur
  omega

/-- Mirrors teacher mixer weight update in `core/online_apm.h`. -/
def teacherWeightUpdate (w err xj : Int) (cur : Nat) : Int :=
  let denom : Int := Int.ofNat (ocaIsqrt (cur + 12000) * 30)
  let step := (err * xj).tdiv denom
  clampInt (w + step) (-65536) 65536

theorem teacherWeightUpdate_bounded (w err xj : Int) (cur : Nat) :
    -65536 ≤ teacherWeightUpdate w err xj cur ∧ teacherWeightUpdate w err xj cur ≤ 65536 := by
  unfold teacherWeightUpdate clampInt
  dsimp only
  omega

theorem fisher_product_fits_i64 (err xj : Int)
    (herr : -65536 ≤ err ∧ err ≤ 65536) (hx : -1024 ≤ xj ∧ xj ≤ 1024) :
    -(2 ^ 62 : Int) ≤ err * xj ∧ err * xj ≤ (2 ^ 62 : Int) := by
  have h1 : err.natAbs ≤ 65536 := by omega
  have h2 : xj.natAbs ≤ 1024 := by omega
  have hm : (err * xj).natAbs ≤ 65536 * 1024 := by
    rw [Int.natAbs_mul]
    exact Nat.mul_le_mul h1 h2
  omega

/-- Generic lockstep replay for `OCA1`'s state update (APM tables, Fisher array, weights). -/
theorem oca_replay_sync {S P : Type} (predict : S → P) (update : S → Bool → S)
    (decodeBit : P → P → Bool → Bool) (exact : ∀ p y, decodeBit p p y = y)
    (bits : List Bool) (a b : S) (same : a = b) :
    (bits.foldl (fun pair y =>
      (update pair.1 y, update pair.2 (decodeBit (predict pair.1) (predict pair.2) y)))
      (a, b)).1 =
    (bits.foldl (fun pair y =>
      (update pair.1 y, update pair.2 (decodeBit (predict pair.1) (predict pair.2) y)))
      (a, b)).2 := by
  induction bits generalizing a b with
  | nil => exact same
  | cons y ys ih =>
    subst b
    simp only [List.foldl_cons, exact]
    exact ih _ _ rfl

end MinArc.OCA1
