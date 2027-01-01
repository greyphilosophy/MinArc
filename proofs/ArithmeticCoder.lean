import Std

/-!
# Formal verification of MinArc's 32-bit binary arithmetic coder (`core/codec.h`)

Models the exact 32-bit integer arithmetic, interval splitting, E1/E2/E3
renormalization loop, deterministic probability bypass (`p = 0` and `p = 2^30`),
`finish()` termination, and `check_end()` padding check in `core/codec.h`.

Verified properties (pure kernel proofs; no `sorry`, no `native_decide`):
- `mid_mul_no_u64_overflow`: `(hi - lo + 1) * (2^30 - p) < 2^64` (no `uint64_t` overflow).
- `mid_interior`: for every normalized interval and `1 ≤ p < 2^30`,
  `lo < mid ≤ hi` (no `uint32_t` wraparound).
- `narrow_valid`, `narrow_partition`: subintervals are nonempty, disjoint,
  bounded by `2^32`, and partition `[lo, hi]`.
- `renormPair_valid_and_doubles`, `renormEnc_32_inv`: every E1/E2/E3 step doubles
  `hi - lo + 1`, so normalization always terminates with `Inv lo hi` in ≤ 32 steps.
- `e3_xor_eq`: for `2^30 ≤ x < 3 * 2^30` and `b < 2`,
  `((x ^^^ 2^30) * 2 + b) % 2^32 = (x - 2^30) * 2 + b`.
- `finish_check_end`: after consuming `32 + (emitted.length + pending)` bits from
  byte-padded `finishBits`, between 2 and 9 zero bits remain.
- `roundtrip_exact`: for every finite valid sequence of `(p, bit)` pairs, encoding
  with `encodeAll`, closing with `finishBits`, zero-padding to a byte boundary,
  and decoding with `decodeAll` recovers the exact original bit sequence and
  satisfies `check_end`.

Trust boundary: Lean verifies this faithful model of `core/codec.h`. Equivalence
with compiled C++ execution is cross-checked by a separate differential test.
-/

namespace MinArc.ArithmeticCoder

abbrev W32 : Nat := 4294967296
abbrev MASK : Nat := 4294967295
abbrev HALF : Nat := 2147483648
abbrev QUARTER : Nat := 1073741824
abbrev THREE_Q : Nat := 3221225472

private theorem pow2_10 : (2 : Nat) ^ 10 = 1024 := rfl
private theorem pow2_30 : (2 : Nat) ^ 30 = 1073741824 := by
  rw [show (30 : Nat) = 10 + (10 + 10) from rfl, Nat.pow_add, Nat.pow_add, pow2_10]
private theorem pow2_31 : (2 : Nat) ^ 31 = 2147483648 := by
  rw [Nat.pow_succ, pow2_30]
private theorem pow2_32 : (2 : Nat) ^ 32 = 4294967296 := by
  rw [Nat.pow_succ, pow2_31]

private theorem rep_add {α} (a b : Nat) (x : α) :
    List.replicate (a + b) x = List.replicate a x ++ List.replicate b x := by
  induction a with
  | zero => simp
  | succ a ih =>
    rw [Nat.succ_add, List.replicate_succ, ih, List.replicate_succ, List.cons_append]

private theorem rep_succ_append {α} (n : Nat) (x : α) :
    List.replicate (n + 1) x = List.replicate n x ++ [x] := by
  simpa using rep_add n 1 x

private theorem bool_toNat_lt2 (b : Bool) : b.toNat < 2 := by
  cases b <;> decide

/-- Normalized interval invariant between `AC::code` calls in `core/codec.h`. -/
def Inv (lo hi : Nat) : Prop :=
  lo < 2147483648 ∧ 2147483648 ≤ hi ∧ hi < 4294967296 ∧
  ¬ (1073741824 ≤ lo ∧ hi < 3221225472)

theorem inv_init : Inv 0 MASK := by
  unfold Inv MASK; omega

theorem inv_span {lo hi : Nat} (h : Inv lo hi) : QUARTER + 2 ≤ hi - lo + 1 := by
  rcases h with ⟨hl, hh, hw, hne⟩
  unfold QUARTER
  by_cases hq : 1073741824 ≤ lo
  · have : 3221225472 ≤ hi := by omega
    omega
  · omega

theorem inv_lt {lo hi : Nat} (h : Inv lo hi) : lo < hi := by
  have hs := inv_span h
  unfold QUARTER at hs
  omega

/-- Split point matching `U mid = lo + (((W(hi)-lo+1)*((1u<<30)-p))>>30);`. -/
def mid (lo hi p : Nat) : Nat :=
  lo + ((hi - lo + 1) * (QUARTER - p)) / QUARTER

theorem mid_mul_no_u64_overflow {lo hi p : Nat} (hw : hi < W32) (hp : p < QUARTER) :
    (hi - lo + 1) * (QUARTER - p) < 2 ^ 64 := by
  unfold W32 QUARTER at *
  have h1 : hi - lo + 1 ≤ 4294967296 := by omega
  have h2 : 1073741824 - p ≤ 1073741824 := by omega
  have hmul : (hi - lo + 1) * (1073741824 - p) ≤ 4294967296 * 1073741824 :=
    Nat.mul_le_mul h1 h2
  exact Nat.lt_of_le_of_lt hmul (by omega)

theorem mid_interior {lo hi p : Nat} (h : Inv lo hi) (hp0 : 1 ≤ p) (hp1 : p < QUARTER) :
    lo < mid lo hi p ∧ mid lo hi p ≤ hi := by
  unfold mid
  have hspan : QUARTER + 2 ≤ hi - lo + 1 := inv_span h
  unfold QUARTER at hspan hp1 ⊢
  have hq1 : 1 ≤ 1073741824 - p := by omega
  have hq2 : 1073741824 - p < 1073741824 := by omega
  have hpos : 0 < 1073741824 := by decide
  have hprod_lo : 1073741824 ≤ (hi - lo + 1) * (1073741824 - p) := by
    calc 1073741824
        ≤ hi - lo + 1 := by omega
      _ = (hi - lo + 1) * 1 := (Nat.mul_one _).symm
      _ ≤ (hi - lo + 1) * (1073741824 - p) := Nat.mul_le_mul_left _ hq1
  have hstep_lo : 1 ≤ ((hi - lo + 1) * (1073741824 - p)) / 1073741824 :=
    (Nat.le_div_iff_mul_le hpos).mpr (by simpa using hprod_lo)
  have hprod_hi : (hi - lo + 1) * (1073741824 - p) < (hi - lo + 1) * 1073741824 :=
    Nat.mul_lt_mul_of_pos_left hq2 (by omega)
  have hstep_hi : ((hi - lo + 1) * (1073741824 - p)) / 1073741824 < hi - lo + 1 :=
    (Nat.div_lt_iff_lt_mul hpos).mpr hprod_hi
  omega

/-- Interval narrowing matching `if (bit) lo = mid; else hi = mid - 1;`. -/
def narrow (lo hi p : Nat) (bit : Bool) : Nat × Nat :=
  let m := mid lo hi p
  if bit then (m, hi) else (lo, m - 1)

theorem narrow_valid {lo hi p : Nat} (h : Inv lo hi) (hp0 : 1 ≤ p) (hp1 : p < QUARTER)
    (bit : Bool) :
    let (lo', hi') := narrow lo hi p bit
    lo' ≤ hi' ∧ hi' < W32 := by
  have ⟨hm0, hm1⟩ := mid_interior h hp0 hp1
  have hw := h.2.2.1
  unfold narrow W32
  cases bit <;> dsimp <;> omega

theorem narrow_partition {lo hi p v : Nat} (h : Inv lo hi) (hp0 : 1 ≤ p) (hp1 : p < QUARTER) :
    (lo ≤ v ∧ v ≤ hi) ↔
      (v < mid lo hi p ∧ (narrow lo hi p false).1 ≤ v ∧ v ≤ (narrow lo hi p false).2) ∨
      (mid lo hi p ≤ v ∧ (narrow lo hi p true).1 ≤ v ∧ v ≤ (narrow lo hi p true).2) := by
  have ⟨hm0, hm1⟩ := mid_interior h hp0 hp1
  simp only [narrow, Bool.false_eq_true, ↓reduceIte]
  omega

/-- Exact bit emission matching `emit(bit)` in `core/codec.h`. -/
def emit (b : Bool) (pending : Nat) : List Bool :=
  b :: List.replicate pending (!b)

/-- Read the next `n` bits big-endian, zero-padding past end of list. -/
def readBitsAux : Nat → List Bool → Nat
  | 0, _ => 0
  | _ + 1, [] => 0
  | n + 1, b :: bs => b.toNat * 2 ^ n + readBitsAux n bs

abbrev read32 (bs : List Bool) : Nat := readBitsAux 32 bs

theorem readBitsAux_lt (n : Nat) (bs : List Bool) : readBitsAux n bs < 2 ^ n := by
  induction n generalizing bs with
  | zero => simp [readBitsAux]
  | succ n ih =>
    cases bs with
    | nil =>
      simp only [readBitsAux]
      exact Nat.pow_pos (by omega)
    | cons b bs =>
      simp only [readBitsAux]
      have h := ih bs
      have hp : 2 ^ (n + 1) = 2 * 2 ^ n := by rw [Nat.pow_succ, Nat.mul_comm]
      cases b <;> simp only [Bool.toNat_false, Bool.toNat_true, Nat.zero_mul, Nat.one_mul,
        Nat.zero_add] <;> omega

theorem read32_lt (bs : List Bool) : read32 bs < W32 := by
  unfold W32
  exact readBitsAux_lt 32 bs

theorem readBitsAux_succ_tail (n : Nat) (bs : List Bool) :
    readBitsAux (n + 1) bs = readBitsAux n bs * 2 + (bs.getD n false).toNat := by
  induction n generalizing bs with
  | zero =>
    cases bs with
    | nil => simp [readBitsAux]
    | cons _ _ => simp [readBitsAux]
  | succ n ih =>
    cases bs with
    | nil => simp [readBitsAux]
    | cons b bs =>
      have h := ih bs
      have hp : 2 ^ (n + 1) = 2 ^ n * 2 := Nat.pow_succ 2 n
      simp only [readBitsAux, List.getD_cons_succ, h]
      cases b <;> simp [hp, Nat.add_mul, Nat.add_assoc]

theorem readBitsAux_shift (n : Nat) (b : Bool) (bs : List Bool) :
    (readBitsAux (n + 1) (b :: bs) * 2 + (bs.getD n false).toNat) % 2 ^ (n + 1) =
      readBitsAux (n + 1) bs := by
  have h1 : readBitsAux (n + 1) (b :: bs) = b.toNat * 2 ^ n + readBitsAux n bs := rfl
  have h2 := readBitsAux_succ_tail n bs
  have hlt := readBitsAux_lt (n + 1) bs
  have hp : 2 ^ (n + 1) = 2 ^ n * 2 := Nat.pow_succ 2 n
  have hsum :
      readBitsAux (n + 1) (b :: bs) * 2 + (bs.getD n false).toNat =
      b.toNat * 2 ^ (n + 1) + readBitsAux (n + 1) bs := by
    rw [h1, h2]
    cases b <;> simp [hp, Nat.add_mul, Nat.add_assoc]
  rw [hsum]
  cases b <;> simp [Nat.mod_eq_of_lt hlt]

theorem read32_shift (b : Bool) (bs : List Bool) :
    (read32 (b :: bs) * 2 + (bs.getD 31 false).toNat) % W32 = read32 bs := by
  unfold W32
  exact readBitsAux_shift 31 b bs

theorem read32_cons_false (bs : List Bool) :
    read32 (false :: bs) = readBitsAux 31 bs := by
  simp [read32, readBitsAux]

theorem read32_cons_true (bs : List Bool) :
    read32 (true :: bs) = HALF + readBitsAux 31 bs := by
  simp [read32, readBitsAux, HALF]

theorem read32_cons_false_true (bs : List Bool) :
    read32 (false :: true :: bs) = QUARTER + readBitsAux 30 bs := by
  simp [read32, readBitsAux, QUARTER]

theorem read32_cons_true_false (bs : List Bool) :
    read32 (true :: false :: bs) = HALF + readBitsAux 30 bs := by
  simp [read32, readBitsAux, HALF]

theorem read32_cons_false_lt_half (bs : List Bool) : read32 (false :: bs) < HALF := by
  rw [read32_cons_false]; unfold HALF; exact readBitsAux_lt 31 bs

theorem read32_cons_true_ge_half (bs : List Bool) : HALF ≤ read32 (true :: bs) := by
  rw [read32_cons_true]; omega

theorem read32_cons_false_true_range (bs : List Bool) :
    QUARTER ≤ read32 (false :: true :: bs) ∧ read32 (false :: true :: bs) < HALF := by
  rw [read32_cons_false_true]
  have h := readBitsAux_lt 30 bs
  unfold QUARTER HALF; omega

theorem read32_cons_true_false_range (bs : List Bool) :
    HALF ≤ read32 (true :: false :: bs) ∧ read32 (true :: false :: bs) < THREE_Q := by
  rw [read32_cons_true_false]
  have h := readBitsAux_lt 30 bs
  unfold HALF THREE_Q; omega

private theorem testBit_eq_decide (a k : Nat) :
    a.testBit k = decide ((a / 2 ^ k) % 2 = 1) := by
  have h1 : a.testBit k = ((a / 2 ^ k) % 2 != 0) := by
    simp [Nat.testBit, Nat.shiftRight_eq_div_pow, Nat.and_one_is_mod]
  rw [h1]
  have hlt : (a / 2 ^ k) % 2 < 2 := Nat.mod_lt _ (by omega)
  cases h : (a / 2 ^ k) % 2 with
  | zero => simp
  | succ m =>
    have hm : m = 0 := by omega
    subst hm; simp

private theorem xor_pow2_general (x k : Nat) (hx0 : 2 ^ k ≤ x) (hx1 : x < 3 * 2 ^ k) :
    x ^^^ 2 ^ k = if x < 2 * 2 ^ k then x - 2 ^ k else x + 2 ^ k := by
  apply Nat.eq_of_testBit_eq
  intro i
  rw [Nat.testBit_xor, Nat.testBit_two_pow]
  by_cases hi : k = i
  · subst hi
    simp only [decide_true, Bool.bne_true, testBit_eq_decide]
    have hpos : 0 < 2 ^ k := Nat.pow_pos (by omega)
    by_cases hx : x < 2 * 2 ^ k
    · simp only [if_pos hx]
      have hd1 : x / 2 ^ k = 1 := by
        have hle : 1 * 2 ^ k ≤ x := by simpa using hx0
        have hlt : x < 2 * 2 ^ k := hx
        exact Nat.le_antisymm (Nat.lt_succ_iff.mp ((Nat.div_lt_iff_lt_mul hpos).mpr hlt))
          ((Nat.le_div_iff_mul_le hpos).mpr hle)
      have hd2 : (x - 2 ^ k) / 2 ^ k = 0 := Nat.div_eq_of_lt (by omega)
      rw [hd1, hd2]; rfl
    · simp only [if_neg hx]
      have hge2 : 2 * 2 ^ k ≤ x := by omega
      have hd1 : x / 2 ^ k = 2 :=
        Nat.le_antisymm (Nat.lt_succ_iff.mp ((Nat.div_lt_iff_lt_mul hpos).mpr hx1))
          ((Nat.le_div_iff_mul_le hpos).mpr hge2)
      have hd2 : (x + 2 ^ k) / 2 ^ k = 3 := by
        have hadd : x + 2 ^ k = x + 1 * 2 ^ k := by omega
        rw [hadd, Nat.add_mul_div_right _ _ hpos, hd1]
      rw [hd1, hd2]; rfl
  · simp only [hi, decide_false, Bool.bne_false, testBit_eq_decide]
    by_cases hlt : i < k
    · have hp : 2 ^ k = 2 ^ (k - i) * 2 ^ i := by
        rw [← Nat.pow_add]; congr 1; omega
      have hev : 2 ^ (k - i) = 2 * 2 ^ (k - i - 1) := by
        have hs : k - i = (k - i - 1) + 1 := by omega
        calc 2 ^ (k - i) = 2 ^ ((k - i - 1) + 1) := congrArg (2 ^ ·) hs
          _ = 2 ^ (k - i - 1) * 2 := Nat.pow_succ 2 _
          _ = 2 * 2 ^ (k - i - 1) := Nat.mul_comm _ _
      have hpos : 0 < 2 ^ i := Nat.pow_pos (by omega)
      let m := 2 ^ (k - i - 1)
      have hk_eq : 2 ^ k = (2 * m) * 2 ^ i := by rw [hp, hev]
      by_cases hx : x < 2 * 2 ^ k
      · simp only [if_pos hx]
        have hd : x = (x - 2 ^ k) + (2 * m) * 2 ^ i := by omega
        have hdiv : x / 2 ^ i = (x - 2 ^ k) / 2 ^ i + 2 * m := by
          have h := Nat.add_mul_div_right (x - 2 ^ k) (2 * m) hpos
          rwa [← hd] at h
        rw [hdiv, Nat.add_mul_mod_self_left]
      · simp only [if_neg hx]
        have hd : x + 2 ^ k = x + (2 * m) * 2 ^ i := by omega
        have hdiv : (x + 2 ^ k) / 2 ^ i = x / 2 ^ i + 2 * m := by
          rw [hd]; exact Nat.add_mul_div_right x (2 * m) hpos
        rw [hdiv, Nat.add_mul_mod_self_left]
    · have hgt : k + 1 ≤ i := by omega
      have hpow_i : 2 ^ (k + 1) ≤ 2 ^ i := Nat.pow_le_pow_right (by omega) hgt
      have h2k : 2 ^ (k + 1) = 2 * 2 ^ k := by rw [Nat.pow_succ, Nat.mul_comm]
      by_cases hx : x < 2 * 2 ^ k
      · simp only [if_pos hx]
        rw [Nat.div_eq_of_lt (by omega), Nat.div_eq_of_lt (by omega)]
      · simp only [if_neg hx]
        by_cases hki : i = k + 1
        · subst hki
          have hpos : 0 < 2 ^ (k + 1) := Nat.pow_pos (by omega)
          have hd1 : x / 2 ^ (k + 1) = 1 :=
            Nat.le_antisymm (Nat.lt_succ_iff.mp ((Nat.div_lt_iff_lt_mul hpos).mpr (by omega)))
              ((Nat.le_div_iff_mul_le hpos).mpr (by omega))
          have hd2 : (x + 2 ^ k) / 2 ^ (k + 1) = 1 :=
            Nat.le_antisymm (Nat.lt_succ_iff.mp ((Nat.div_lt_iff_lt_mul hpos).mpr (by omega)))
              ((Nat.le_div_iff_mul_le hpos).mpr (by omega))
          rw [hd1, hd2]
        · have hge2 : k + 2 ≤ i := by omega
          have h4k : 4 * 2 ^ k ≤ 2 ^ i := by
            have : 2 ^ (k + 2) ≤ 2 ^ i := Nat.pow_le_pow_right (by omega) hge2
            have : 2 ^ (k + 2) = 4 * 2 ^ k := by
              rw [show k + 2 = (k + 1) + 1 from rfl, Nat.pow_succ, h2k]; omega
            omega
          rw [Nat.div_eq_of_lt (by omega), Nat.div_eq_of_lt (by omega)]

/-- E3 XOR identity: flipping bit 30 equals subtracting `2^30` modulo `2^32`. -/
theorem e3_xor_bit (x : Nat) (hx0 : QUARTER ≤ x) (hx1 : x < THREE_Q) :
    x ^^^ QUARTER = if x < HALF then x - QUARTER else x + QUARTER := by
  have hq : QUARTER = 2 ^ 30 := pow2_30.symm
  have hh : HALF = 2 * 2 ^ 30 := by unfold HALF; rw [pow2_30]
  have h3 : THREE_Q = 3 * 2 ^ 30 := by unfold THREE_Q; rw [pow2_30]
  rw [hq, hh]
  exact xor_pow2_general x 30 (hq ▸ hx0) (h3 ▸ hx1)

theorem e3_xor_eq (x b : Nat) (hx0 : QUARTER ≤ x) (hx1 : x < THREE_Q) (hb : b < 2) :
    ((x ^^^ QUARTER) * 2 + b) % W32 = (x - QUARTER) * 2 + b := by
  rw [e3_xor_bit x hx0 hx1]
  unfold W32 QUARTER HALF THREE_Q at *
  split <;> rename_i hx
  · exact Nat.mod_eq_of_lt (by omega)
  · have hwrap : (x + 1073741824) * 2 + b = 4294967296 + ((x - 1073741824) * 2 + b) := by omega
    rw [hwrap, Nat.add_mod_left]
    exact Nat.mod_eq_of_lt (by omega)

/-- Renormalization branch classifier matching `core/codec.h` lines 23–25. -/
inductive RenormKind where
  | e1 | e2 | e3 | stop
  deriving DecidableEq, Repr

def classify (lo hi : Nat) : RenormKind :=
  if hi < HALF then .e1
  else if HALF ≤ lo then .e2
  else if QUARTER ≤ lo ∧ hi < THREE_Q then .e3
  else .stop

theorem classify_stop_iff_inv {lo hi : Nat} (hw : hi < W32) :
    classify lo hi = .stop ↔ Inv lo hi := by
  unfold classify Inv W32 HALF QUARTER THREE_Q at *
  constructor
  · intro h
    split at h
    · cases h
    · split at h
      · cases h
      · split at h
        · cases h
        · omega
  · rintro ⟨hl, hh, _, hne⟩
    have h1 : ¬ hi < 2147483648 := by omega
    have h2 : ¬ 2147483648 ≤ lo := by omega
    simp [h1, h2, hne]

def renormPair (lo hi : Nat) : Nat × Nat :=
  match classify lo hi with
  | .e1 => (lo * 2, hi * 2 + 1)
  | .e2 => ((lo - HALF) * 2, (hi - HALF) * 2 + 1)
  | .e3 => ((lo - QUARTER) * 2, (hi - QUARTER) * 2 + 1)
  | .stop => (lo, hi)

theorem renormPair_valid_and_doubles {lo hi : Nat} (hle : lo ≤ hi) (hw : hi < W32)
    (hstep : classify lo hi ≠ .stop) :
    let (lo', hi') := renormPair lo hi
    lo' ≤ hi' ∧ hi' < W32 ∧ hi' - lo' + 1 = 2 * (hi - lo + 1) := by
  unfold renormPair classify W32 HALF QUARTER THREE_Q at *
  by_cases h1 : hi < 2147483648
  · simp [h1]; omega
  · by_cases h2 : 2147483648 ≤ lo
    · simp [h1, h2]; omega
    · by_cases h3 : 1073741824 ≤ lo ∧ hi < 3221225472
      · simp [h1, h2, h3]; omega
      · exact False.elim (hstep (by simp [h1, h2, h3]))

/-- Encoder state matching `AC` in `core/codec.h`. -/
structure EncState where
  lo : Nat
  hi : Nat
  pending : Nat
  emitted : List Bool
  deriving Repr, DecidableEq

def EncState.init : EncState := ⟨0, MASK, 0, []⟩

/-- Decoder state matching `AC` with `dec = true` in `core/codec.h`. -/
structure DecState where
  lo : Nat
  hi : Nat
  x : Nat
  rest : List Bool
  deriving Repr, DecidableEq

def DecState.init (stream : List Bool) : DecState :=
  ⟨0, MASK, read32 stream, stream.drop 32⟩

def nextBit (bs : List Bool) : Bool × List Bool :=
  match bs with
  | [] => (false, [])
  | b :: bs => (b, bs)

def renormEnc (lo hi pending : Nat) (emitted : List Bool) : Nat → Nat × Nat × Nat × List Bool
  | 0 => (lo, hi, pending, emitted)
  | fuel + 1 =>
    match classify lo hi with
    | .e1 => renormEnc (lo * 2) (hi * 2 + 1) 0 (emitted ++ emit false pending) fuel
    | .e2 => renormEnc ((lo - HALF) * 2) ((hi - HALF) * 2 + 1) 0 (emitted ++ emit true pending) fuel
    | .e3 => renormEnc ((lo - QUARTER) * 2) ((hi - QUARTER) * 2 + 1) (pending + 1) emitted fuel
    | .stop => (lo, hi, pending, emitted)

def renormDec (lo hi x : Nat) (rest : List Bool) : Nat → DecState
  | 0 => ⟨lo, hi, x, rest⟩
  | fuel + 1 =>
    match classify lo hi with
    | .stop => ⟨lo, hi, x, rest⟩
    | .e1 =>
      let (b, rest') := nextBit rest
      renormDec ((lo * 2) % W32) ((hi * 2 + 1) % W32) ((x * 2 + b.toNat) % W32) rest' fuel
    | .e2 =>
      let (b, rest') := nextBit rest
      renormDec (((lo - HALF) * 2) % W32) (((hi - HALF) * 2 + 1) % W32)
        ((x * 2 + b.toNat) % W32) rest' fuel
    | .e3 =>
      let (b, rest') := nextBit rest
      renormDec (((lo ^^^ QUARTER) * 2) % W32) (((hi ^^^ QUARTER) * 2 + 1) % W32)
        (((x ^^^ QUARTER) * 2 + b.toNat) % W32) rest' fuel

private theorem span_double_mul (span fuel : Nat) :
    (2 * span) * 2 ^ fuel = span * 2 ^ (fuel + 1) := by
  rw [Nat.pow_succ, Nat.mul_comm 2 span, Nat.mul_assoc, Nat.mul_comm 2 (2 ^ fuel)]

theorem renormEnc_terminates (fuel lo hi pending : Nat) (emitted : List Bool)
    (hle : lo ≤ hi) (hw : hi < W32)
    (hfuel : W32 ≤ (hi - lo + 1) * 2 ^ fuel) :
    let (lo', hi', _, _) := renormEnc lo hi pending emitted fuel
    Inv lo' hi' := by
  induction fuel generalizing lo hi pending emitted with
  | zero =>
    simp only [Nat.pow_zero, Nat.mul_one] at hfuel
    unfold W32 at hfuel hw
    have hlo : lo = 0 := by omega
    have hhi : hi = MASK := by unfold MASK; omega
    subst hlo; subst hhi
    exact inv_init
  | succ fuel ih =>
    unfold renormEnc
    cases hc : classify lo hi with
    | stop => exact (classify_stop_iff_inv hw).mp hc
    | e1 =>
      have hv := renormPair_valid_and_doubles hle hw (by rw [hc]; decide)
      simp only [renormPair, hc] at hv
      apply ih _ _ _ _ hv.1 hv.2.1
      rw [hv.2.2]
      rwa [span_double_mul]
    | e2 =>
      have hv := renormPair_valid_and_doubles hle hw (by rw [hc]; decide)
      simp only [renormPair, hc] at hv
      apply ih _ _ _ _ hv.1 hv.2.1
      rw [hv.2.2]
      rwa [span_double_mul]
    | e3 =>
      have hv := renormPair_valid_and_doubles hle hw (by rw [hc]; decide)
      simp only [renormPair, hc] at hv
      apply ih _ _ _ _ hv.1 hv.2.1
      rw [hv.2.2]
      rwa [span_double_mul]

theorem renormEnc_32_inv (lo hi pending : Nat) (emitted : List Bool)
    (hle : lo ≤ hi) (hw : hi < W32) :
    let (lo', hi', _, _) := renormEnc lo hi pending emitted 32
    Inv lo' hi' := by
  apply renormEnc_terminates 32 lo hi pending emitted hle hw
  unfold W32
  have hpos : 1 ≤ hi - lo + 1 := by omega
  have hp : (4294967296 : Nat) = 1 * 2 ^ 32 := by rw [Nat.one_mul, pow2_32]
  rw [hp]
  exact Nat.mul_le_mul_right _ hpos

/-- One `AC::code<false>` call. -/
def encStep (e : EncState) (p : Nat) (bit : Bool) : EncState :=
  if p = 0 ∨ p = QUARTER then e
  else
    let (lo1, hi1) := narrow e.lo e.hi p bit
    let (lo2, hi2, pend2, em2) := renormEnc lo1 hi1 e.pending e.emitted 32
    ⟨lo2, hi2, pend2, em2⟩

theorem encStep_preserves_inv (e : EncState) (p : Nat) (bit : Bool)
    (hinv : Inv e.lo e.hi) (hp : p ≤ QUARTER) :
    Inv (encStep e p bit).lo (encStep e p bit).hi := by
  unfold encStep
  split
  · exact hinv
  · rename_i hne
    have hp0 : 1 ≤ p := by omega
    have hp1 : p < QUARTER := by omega
    have hv := narrow_valid hinv hp0 hp1 bit
    exact renormEnc_32_inv _ _ _ _ hv.1 hv.2

/-- One `AC::code<true>` call. -/
def decStep (d : DecState) (p : Nat) : Bool × DecState :=
  if p = 0 then (false, d)
  else if p = QUARTER then (true, d)
  else
    let m := mid d.lo d.hi p
    let bit := decide (m ≤ d.x)
    let (lo1, hi1) := narrow d.lo d.hi p bit
    (bit, renormDec lo1 hi1 d.x d.rest 32)

/-- Encode a sequence of `(probability, bit)` pairs. -/
def encodeAll (e : EncState) : List (Nat × Bool) → EncState
  | [] => e
  | (p, b) :: rest => encodeAll (encStep e p b) rest

theorem encodeAll_preserves_inv (seq : List (Nat × Bool)) (e : EncState)
    (hinv : Inv e.lo e.hi) (hp : ∀ pb ∈ seq, pb.1 ≤ QUARTER) :
    Inv (encodeAll e seq).lo (encodeAll e seq).hi := by
  induction seq generalizing e with
  | nil => exact hinv
  | cons pb rest ih =>
    apply ih _ (encStep_preserves_inv e pb.1 pb.2 hinv (hp pb (by simp)))
    intro q hq
    exact hp q (by simp [hq])

/-- Decode a sequence of probabilities into recovered bits and final state. -/
def decodeAll (d : DecState) : List Nat → List Bool × DecState
  | [] => ([], d)
  | p :: ps =>
    let (b, d') := decStep d p
    let (bs, d'') := decodeAll d' ps
    (b :: bs, d'')

/-- `AC::finish`: `pending++; emit(lo >> 30); b.put(0, 32);`. -/
def finishBits (e : EncState) : List Bool :=
  e.emitted ++ emit (decide (QUARTER ≤ e.lo)) (e.pending + 1) ++ List.replicate 32 false

/-- Zero-pad to a byte boundary (`0..7` bits), matching `Bits::put`. -/
def padToByte (bs : List Bool) : List Bool :=
  if bs.length % 8 = 0 then bs else bs ++ List.replicate (8 - bs.length % 8) false

theorem padToByte_length_mod8 (bs : List Bool) : (padToByte bs).length % 8 = 0 := by
  unfold padToByte
  by_cases h : bs.length % 8 = 0
  · simp [h]
  · simp [h, List.length_append, List.length_replicate]; omega

theorem padToByte_append_zeros (bs : List Bool) :
    ∃ k, k ≤ 7 ∧ padToByte bs = bs ++ List.replicate k false := by
  unfold padToByte
  by_cases h : bs.length % 8 = 0
  · exact ⟨0, by omega, by simp [h]⟩
  · exact ⟨8 - bs.length % 8, by omega, by simp [h]⟩

/-- `AC::check_end` remainder check: `2 ≤ rest.length ≤ 9` and all remaining bits are `false`. -/
theorem finish_check_end (e : EncState) :
    let padded := padToByte (finishBits e)
    let consumed := 32 + (e.emitted.length + e.pending)
    let rest := padded.drop consumed
    2 ≤ rest.length ∧ rest.length ≤ 9 ∧ rest.all (fun b => b == false) = true := by
  obtain ⟨k, hk, hpad⟩ := padToByte_append_zeros (finishBits e)
  let pref := e.emitted ++ emit (decide (QUARTER ≤ e.lo)) (e.pending + 1)
  have hpref : pref.length = e.emitted.length + e.pending + 2 := by
    simp [pref, emit, List.length_append, List.length_cons, List.length_replicate]; omega
  have hdrop : (padToByte (finishBits e)).drop (32 + (e.emitted.length + e.pending)) =
      List.replicate (2 + k) false := by
    rw [hpad, finishBits, List.append_assoc]
    change (pref ++ (List.replicate 32 false ++ List.replicate k false)).drop
      (32 + (e.emitted.length + e.pending)) = List.replicate (2 + k) false
    have hdrop_ge : ∀ {α} (a b : List α) (n : Nat), a.length ≤ n → (a ++ b).drop n = b.drop (n - a.length) := by
      intro α a b n hle
      induction a generalizing n with
      | nil => simp
      | cons x xs ih =>
        cases n with
        | zero => simp at hle
        | succ n =>
          have hle' : xs.length ≤ n := by
            simp only [List.length_cons] at hle; exact Nat.le_of_succ_le_succ hle
          simp only [List.cons_append, List.drop_succ_cons, List.length_cons, Nat.succ_sub_succ]
          exact ih n hle'
    rw [hdrop_ge pref _ _ (by omega)]
    have hsub : 32 + (e.emitted.length + e.pending) - pref.length = 30 := by omega
    rw [hsub, ← rep_add 32 k false]
    have h32 : 32 + k = 30 + (2 + k) := by omega
    rw [h32, rep_add 30 (2 + k) false, hdrop_ge (List.replicate 30 false) _ _ (by simp)]
    simp
  simp only [hdrop, List.length_replicate, List.all_replicate]
  exact ⟨by omega, by omega, by simp⟩

/-- Helper: `nextBit (bs.drop 31) = (bs.getD 31 false, bs.drop 32)`. -/
theorem nextBit_drop31 (bs : List Bool) :
    nextBit (bs.drop 31) = (bs.getD 31 false, bs.drop 32) := by
  cases h : bs.drop 31 with
  | nil =>
    have hlen : bs.length ≤ 31 := by
      have hlen0 : (bs.drop 31).length = 0 := by rw [h]; rfl
      rw [List.length_drop] at hlen0; omega
    have hg : bs.getD 31 false = false := by
      simp [List.getD_eq_getElem?_getD, List.getElem?_eq_none hlen]
    have hd : bs.drop 32 = [] := List.drop_eq_nil_of_le (by omega)
    rw [hg, hd]; rfl
  | cons b rest =>
    have h1 : (bs.drop 31).getD 0 false = b := by rw [h]; rfl
    simp only [List.getD_eq_getElem?_getD, List.getElem?_drop] at h1
    have hget : bs.getD 31 false = b := by simpa [List.getD_eq_getElem?_getD] using h1
    have hd : bs.drop 32 = rest := by
      have : bs.drop 32 = (bs.drop 31).drop 1 := by simp [List.drop_drop]
      rw [this, h]; rfl
    rw [hget, hd]; rfl

theorem dec_e1_back (lo hi : Nat) (bs : List Bool)
    (hh : hi < HALF) (hx : lo * 2 ≤ read32 bs ∧ read32 bs ≤ hi * 2 + 1) :
    let (b, rest') := nextBit ((false :: bs).drop 32)
    (lo * 2) % W32 = lo * 2 ∧
    (hi * 2 + 1) % W32 = hi * 2 + 1 ∧
    (read32 (false :: bs) * 2 + b.toNat) % W32 = read32 bs ∧
    rest' = bs.drop 32 ∧
    lo ≤ read32 (false :: bs) ∧ read32 (false :: bs) ≤ hi := by
  have hdrop : (false :: bs).drop 32 = bs.drop 31 := rfl
  rw [hdrop, nextBit_drop31]
  have hsh := read32_shift false bs
  have hxlt : read32 (false :: bs) < HALF := read32_cons_false_lt_half bs
  have hnb_lt : (bs.getD 31 false).toNat < 2 := bool_toNat_lt2 _
  unfold W32 HALF at *
  have hsum : read32 (false :: bs) * 2 + (bs.getD 31 false).toNat = read32 bs := by
    rw [Nat.mod_eq_of_lt (by omega)] at hsh; exact hsh
  exact ⟨Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega), hsh, rfl,
    by omega, by omega⟩

theorem dec_e2_back (lo hi : Nat) (bs : List Bool)
    (hle_lh : lo ≤ hi) (hl : HALF ≤ lo) (hw : hi < W32)
    (hx : (lo - HALF) * 2 ≤ read32 bs ∧ read32 bs ≤ (hi - HALF) * 2 + 1) :
    let (b, rest') := nextBit ((true :: bs).drop 32)
    ((lo - HALF) * 2) % W32 = (lo - HALF) * 2 ∧
    ((hi - HALF) * 2 + 1) % W32 = (hi - HALF) * 2 + 1 ∧
    (read32 (true :: bs) * 2 + b.toNat) % W32 = read32 bs ∧
    rest' = bs.drop 32 ∧
    lo ≤ read32 (true :: bs) ∧ read32 (true :: bs) ≤ hi := by
  have hdrop : (true :: bs).drop 32 = bs.drop 31 := rfl
  rw [hdrop, nextBit_drop31]
  have hsh := read32_shift true bs
  have hxge : HALF ≤ read32 (true :: bs) := read32_cons_true_ge_half bs
  have hxlt : read32 (true :: bs) < W32 := read32_lt (true :: bs)
  have hnb_lt : (bs.getD 31 false).toNat < 2 := bool_toNat_lt2 _
  unfold W32 HALF at *
  have hsum : (read32 (true :: bs) - 2147483648) * 2 + (bs.getD 31 false).toNat = read32 bs := by
    have hwrap : read32 (true :: bs) * 2 + (bs.getD 31 false).toNat =
        4294967296 + ((read32 (true :: bs) - 2147483648) * 2 + (bs.getD 31 false).toNat) := by omega
    rw [hwrap, Nat.add_mod_left, Nat.mod_eq_of_lt (by omega)] at hsh
    exact hsh
  have h1 : (lo - 2147483648) * 2 ≤ (read32 (true :: bs) - 2147483648) * 2 + (bs.getD 31 false).toNat := by
    rw [hsum]; exact hx.1
  have h2 : (read32 (true :: bs) - 2147483648) * 2 + (bs.getD 31 false).toNat ≤ (hi - 2147483648) * 2 + 1 := by
    rw [hsum]; exact hx.2
  have hnb_le : (bs.getD 31 false).toNat ≤ 1 := Nat.le_of_lt_succ hnb_lt
  have hb1 : lo ≤ read32 (true :: bs) := by
    have : (lo - 2147483648) * 2 ≤ (read32 (true :: bs) - 2147483648) * 2 + 1 :=
      Nat.le_trans h1 (Nat.add_le_add_left hnb_le _)
    omega
  have hb2 : read32 (true :: bs) ≤ hi := by
    have : (read32 (true :: bs) - 2147483648) * 2 ≤ (hi - 2147483648) * 2 + 1 :=
      Nat.le_trans (Nat.le_add_right _ _) h2
    omega
  have hm1 : ((lo - 2147483648) * 2) % 4294967296 = (lo - 2147483648) * 2 :=
    Nat.mod_eq_of_lt (by omega)
  have hm2 : ((hi - 2147483648) * 2 + 1) % 4294967296 = (hi - 2147483648) * 2 + 1 :=
    Nat.mod_eq_of_lt (by omega)
  exact ⟨hm1, hm2, hsh, rfl, hb1, hb2⟩

theorem dec_e3_back (lo hi : Nat) (b : Bool) (ys : List Bool)
    (hle_lh : lo ≤ hi) (hq : QUARTER ≤ lo) (h3 : hi < THREE_Q)
    (hx : (lo - QUARTER) * 2 ≤ read32 (b :: ys) ∧ read32 (b :: ys) ≤ (hi - QUARTER) * 2 + 1) :
    let (nb, rest') := nextBit ((b :: (!b) :: ys).drop 32)
    ((lo ^^^ QUARTER) * 2) % W32 = (lo - QUARTER) * 2 ∧
    ((hi ^^^ QUARTER) * 2 + 1) % W32 = (hi - QUARTER) * 2 + 1 ∧
    ((read32 (b :: (!b) :: ys) ^^^ QUARTER) * 2 + nb.toNat) % W32 = read32 (b :: ys) ∧
    rest' = (b :: ys).drop 32 ∧
    lo ≤ read32 (b :: (!b) :: ys) ∧ read32 (b :: (!b) :: ys) ≤ hi := by
  have hdrop : (b :: (!b) :: ys).drop 32 = ((!b) :: ys).drop 31 := List.drop_succ_cons
  rw [hdrop, nextBit_drop31]
  have h0lt : (0 : Nat) < 2 := Nat.zero_lt_succ 1
  have h1lt : (1 : Nat) < 2 := Nat.lt_succ_self 1
  have hlo_eq : ((lo ^^^ QUARTER) * 2) % W32 = (lo - QUARTER) * 2 := by
    have h := e3_xor_eq lo 0 hq (by unfold QUARTER THREE_Q at *; omega) h0lt
    rwa [Nat.add_zero, Nat.add_zero] at h
  have hhi_eq : ((hi ^^^ QUARTER) * 2 + 1) % W32 = (hi - QUARTER) * 2 + 1 :=
    e3_xor_eq hi 1 (by unfold QUARTER THREE_Q at *; omega) h3 h1lt
  have hnb_eq : ((!b) :: ys).getD 31 false = ys.getD 30 false := by
    simp only [List.getD_cons_succ]
  have hnb_lt : (ys.getD 30 false).toNat < 2 := bool_toNat_lt2 _
  have htail := readBitsAux_succ_tail 30 ys
  have hx_sum : (read32 (b :: (!b) :: ys) - QUARTER) * 2 + (ys.getD 30 false).toNat =
      read32 (b :: ys) := by
    cases b with
    | false =>
      rw [Bool.not_false, read32_cons_false_true, read32_cons_false, htail]
      unfold QUARTER
      rw [Nat.add_sub_cancel_left]
    | true =>
      rw [Bool.not_true, read32_cons_true_false, read32_cons_true, htail]
      have hsub : HALF + readBitsAux 30 ys - QUARTER = QUARTER + readBitsAux 30 ys := by
        unfold HALF QUARTER; omega
      rw [hsub, Nat.add_mul, Nat.add_assoc]
      unfold HALF QUARTER; omega
  have hx_eq : ((read32 (b :: (!b) :: ys) ^^^ QUARTER) * 2 +
      (((!b) :: ys).getD 31 false).toNat) % W32 = read32 (b :: ys) := by
    rw [hnb_eq]
    cases b with
    | false =>
      have hxr := read32_cons_false_true_range ys
      have hlt3 : read32 (false :: true :: ys) < THREE_Q := by unfold HALF THREE_Q at *; omega
      rw [Bool.not_false, e3_xor_eq (read32 (false :: true :: ys)) (ys.getD 30 false).toNat hxr.1 hlt3 hnb_lt]
      rw [Bool.not_false] at hx_sum
      exact hx_sum
    | true =>
      have hxr := read32_cons_true_false_range ys
      have hgeQ : QUARTER ≤ read32 (true :: false :: ys) := by unfold QUARTER HALF at *; omega
      rw [Bool.not_true, e3_xor_eq (read32 (true :: false :: ys)) (ys.getD 30 false).toNat hgeQ hxr.2 hnb_lt]
      rw [Bool.not_true] at hx_sum
      exact hx_sum
  have hx_bounds : lo ≤ read32 (b :: (!b) :: ys) ∧ read32 (b :: (!b) :: ys) ≤ hi := by
    have hq_le_x : QUARTER ≤ read32 (b :: (!b) :: ys) := by
      cases b with
      | false => exact (read32_cons_false_true_range ys).1
      | true =>
        have h := (read32_cons_true_false_range ys).1
        have hqh : QUARTER ≤ HALF := by unfold QUARTER HALF; omega
        exact Nat.le_trans hqh h
    have hnb_le : (ys.getD 30 false).toNat ≤ 1 := Nat.le_of_lt_succ hnb_lt
    have h1 : (lo - QUARTER) * 2 ≤ (read32 (b :: (!b) :: ys) - QUARTER) * 2 + 1 := by
      have ha : (lo - QUARTER) * 2 ≤ (read32 (b :: (!b) :: ys) - QUARTER) * 2 + (ys.getD 30 false).toNat := by
        rw [hx_sum]; exact hx.1
      exact Nat.le_trans ha (Nat.add_le_add_left hnb_le _)
    have h2 : (read32 (b :: (!b) :: ys) - QUARTER) * 2 ≤ (hi - QUARTER) * 2 + 1 := by
      have hb : (read32 (b :: (!b) :: ys) - QUARTER) * 2 + (ys.getD 30 false).toNat ≤ (hi - QUARTER) * 2 + 1 := by
        rw [hx_sum]; exact hx.2
      exact Nat.le_trans (Nat.le_add_right _ _) hb
    unfold QUARTER at hq hq_le_x h1 h2; omega
  exact ⟨hlo_eq, hhi_eq, hx_eq, List.drop_succ_cons, hx_bounds.1, hx_bounds.2⟩

/-- Effective decoder view after `pending` E3 steps have been peeled from `tail`. -/
def EffTail (pending : Nat) (tail eff : List Bool) : Prop :=
  match pending with
  | 0 => eff = tail
  | k + 1 => ∃ b r, tail = b :: List.replicate (k + 1) (!b) ++ r ∧ eff = b :: r

/-- `ValidPair` matches `AC::code`'s domain: `p ≤ 2^30`, deterministic bypass bits agree. -/
def ValidPair (pb : Nat × Bool) : Prop :=
  pb.1 ≤ QUARTER ∧ (pb.1 = 0 → pb.2 = false) ∧ (pb.1 = QUARTER → pb.2 = true)

/-- Backward renormalization round-trip matching `renormEnc` and `renormDec`. -/
theorem renorm_roundtrip (fuel lo hi pending : Nat) (emitted : List Bool)
    (full : List Bool) (hle : lo ≤ hi) (hw : hi < W32)
    (hend : let r := renormEnc lo hi pending emitted fuel
            ∃ tail' eff',
              full = r.2.2.2 ++ tail' ∧ EffTail r.2.2.1 tail' eff' ∧
              r.1 ≤ read32 eff' ∧ read32 eff' ≤ r.2.1) :
    let r := renormEnc lo hi pending emitted fuel
    ∃ tail eff tail' eff',
      full = emitted ++ tail ∧ EffTail pending tail eff ∧
      lo ≤ read32 eff ∧ read32 eff ≤ hi ∧
      full = r.2.2.2 ++ tail' ∧ EffTail r.2.2.1 tail' eff' ∧
      r.1 ≤ read32 eff' ∧ read32 eff' ≤ r.2.1 ∧
      renormDec lo hi (read32 eff) (eff.drop 32) fuel =
        ⟨r.1, r.2.1, read32 eff', eff'.drop 32⟩ := by
  induction fuel generalizing lo hi pending emitted with
  | zero =>
    obtain ⟨tail', eff', hf, heff, hlo, hhi⟩ := hend
    exact ⟨tail', eff', tail', eff', hf, heff, hlo, hhi, hf, heff, hlo, hhi, rfl⟩
  | succ fuel ih =>
    cases hc : classify lo hi with
    | stop =>
      have he : renormEnc lo hi pending emitted (fuel + 1) = (lo, hi, pending, emitted) := by
        simp [renormEnc, hc]
      have hd : ∀ x rest, renormDec lo hi x rest (fuel + 1) = ⟨lo, hi, x, rest⟩ := by
        intro x rest; simp [renormDec, hc]
      rw [he] at hend ⊢
      obtain ⟨tail', eff', hf, heff, hlo, hhi⟩ := hend
      exact ⟨tail', eff', tail', eff', hf, heff, hlo, hhi, hf, heff, hlo, hhi, hd _ _⟩
    | e1 =>
      have hh : hi < HALF := by
        unfold classify at hc
        split at hc
        · assumption
        · split at hc
          · cases hc
          · split at hc <;> cases hc
      have he : renormEnc lo hi pending emitted (fuel + 1) =
          renormEnc (lo * 2) (hi * 2 + 1) 0 (emitted ++ emit false pending) fuel := by
        simp [renormEnc, hc]
      rw [he] at hend ⊢
      obtain ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, hdec⟩ :=
        ih (lo * 2) (hi * 2 + 1) 0 (emitted ++ emit false pending)
          (by unfold HALF W32 at *; omega) (by unfold HALF W32 at *; omega) hend
      have he1_eq : e1 = t1 := heff1
      subst he1_eq
      have hst := dec_e1_back lo hi e1 hh ⟨hlo1, hhi1⟩
      refine ⟨emit false pending ++ e1, false :: e1, t', e', ?_, ?_, hst.2.2.2.2.1, hst.2.2.2.2.2,
        hft, hefft, hlot, hhit, ?_⟩
      · simpa [List.append_assoc] using hf1
      · cases pending with
        | zero => simp [EffTail, emit]
        | succ k => exact ⟨false, e1, by simp [emit], rfl⟩
      · simp only [renormDec, hc]
        dsimp only at hst
        rw [hst.1, hst.2.1, hst.2.2.1, hst.2.2.2.1]
        exact hdec
    | e2 =>
      have hl : HALF ≤ lo := by
        unfold classify at hc
        split at hc
        · cases hc
        · split at hc
          · assumption
          · split at hc <;> cases hc
      have he : renormEnc lo hi pending emitted (fuel + 1) =
          renormEnc ((lo - HALF) * 2) ((hi - HALF) * 2 + 1) 0 (emitted ++ emit true pending) fuel := by
        simp [renormEnc, hc]
      rw [he] at hend ⊢
      obtain ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, hdec⟩ :=
        ih ((lo - HALF) * 2) ((hi - HALF) * 2 + 1) 0 (emitted ++ emit true pending)
          (by unfold HALF W32 at *; omega) (by unfold HALF W32 at *; omega) hend
      have he1_eq : e1 = t1 := heff1
      subst he1_eq
      have hst := dec_e2_back lo hi e1 hle hl hw ⟨hlo1, hhi1⟩
      refine ⟨emit true pending ++ e1, true :: e1, t', e', ?_, ?_, hst.2.2.2.2.1, hst.2.2.2.2.2,
        hft, hefft, hlot, hhit, ?_⟩
      · simpa [List.append_assoc] using hf1
      · cases pending with
        | zero => simp [EffTail, emit]
        | succ k => exact ⟨true, e1, by simp [emit], rfl⟩
      · simp only [renormDec, hc]
        dsimp only at hst
        rw [hst.1, hst.2.1, hst.2.2.1, hst.2.2.2.1]
        exact hdec
    | e3 =>
      have hq3 : QUARTER ≤ lo ∧ hi < THREE_Q := by
        unfold classify at hc
        split at hc
        · cases hc
        · split at hc
          · cases hc
          · split at hc
            · assumption
            · cases hc
      have he : renormEnc lo hi pending emitted (fuel + 1) =
          renormEnc ((lo - QUARTER) * 2) ((hi - QUARTER) * 2 + 1) (pending + 1) emitted fuel := by
        simp [renormEnc, hc]
      rw [he] at hend ⊢
      obtain ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, hdec⟩ :=
        ih ((lo - QUARTER) * 2) ((hi - QUARTER) * 2 + 1) (pending + 1) emitted
          (by unfold QUARTER THREE_Q W32 at *; omega) (by unfold QUARTER THREE_Q W32 at *; omega) hend
      obtain ⟨b, r, ht1, he1⟩ := heff1
      subst he1
      have hst := dec_e3_back lo hi b r hle hq3.1 hq3.2 ⟨hlo1, hhi1⟩
      refine ⟨t1, b :: (!b) :: r, t', e', hf1, ?_, hst.2.2.2.2.1, hst.2.2.2.2.2,
        hft, hefft, hlot, hhit, ?_⟩
      · cases pending with
        | zero =>
          simp only [EffTail]
          rw [ht1]; simp [List.replicate_succ]
        | succ k =>
          refine ⟨b, (!b) :: r, ?_, rfl⟩
          rw [ht1, rep_succ_append (k + 1) (!b)]
          simp [List.append_assoc]
      · simp only [renormDec, hc]
        dsimp only at hst
        rw [hst.1, hst.2.1, hst.2.2.1, hst.2.2.2.1]
        exact hdec

private theorem effTail_unique {pending : Nat} {tail e1 e2 : List Bool}
    (h1 : EffTail pending tail e1) (h2 : EffTail pending tail e2) : e1 = e2 := by
  cases pending with
  | zero => exact h1.trans h2.symm
  | succ k =>
    obtain ⟨b1, r1, ht1, he1⟩ := h1
    obtain ⟨b2, r2, ht2, he2⟩ := h2
    rw [ht1] at ht2
    have hpair := List.cons.inj ht2
    cases hpair.1
    have hrep : List.replicate (k + 1) (!b1) ++ r1 = List.replicate (k + 1) (!b1) ++ r2 := hpair.2
    have hr : r1 = r2 := List.append_cancel_left hrep
    rw [he1, he2, hr]

/-- Full multi-symbol backward round-trip induction. -/
theorem encodeAll_roundtrip (seq : List (Nat × Bool)) (e : EncState) (full : List Bool)
    (hinv : Inv e.lo e.hi)
    (hvalid : ∀ pb ∈ seq, ValidPair pb)
    (hend : let eEnd := encodeAll e seq
            ∃ tail' eff',
              full = eEnd.emitted ++ tail' ∧ EffTail eEnd.pending tail' eff' ∧
              eEnd.lo ≤ read32 eff' ∧ read32 eff' ≤ eEnd.hi) :
    let eEnd := encodeAll e seq
    ∃ tail eff tail' eff',
      full = e.emitted ++ tail ∧ EffTail e.pending tail eff ∧
      e.lo ≤ read32 eff ∧ read32 eff ≤ e.hi ∧
      full = eEnd.emitted ++ tail' ∧ EffTail eEnd.pending tail' eff' ∧
      eEnd.lo ≤ read32 eff' ∧ read32 eff' ≤ eEnd.hi ∧
      decodeAll ⟨e.lo, e.hi, read32 eff, eff.drop 32⟩ (seq.map Prod.fst) =
        (seq.map Prod.snd, ⟨eEnd.lo, eEnd.hi, read32 eff', eff'.drop 32⟩) := by
  induction seq generalizing e with
  | nil =>
    obtain ⟨tail', eff', hf, heff, hlo, hhi⟩ := hend
    exact ⟨tail', eff', tail', eff', hf, heff, hlo, hhi, hf, heff, hlo, hhi, rfl⟩
  | cons pb rest ih =>
    have hpb := hvalid pb (by simp)
    have hrest : ∀ q ∈ rest, ValidPair q := fun q hq => hvalid q (by simp [hq])
    have hinv1 := encStep_preserves_inv e pb.1 pb.2 hinv hpb.1
    obtain ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, hdec⟩ :=
      ih (encStep e pb.1 pb.2) hinv1 hrest hend
    by_cases h0 : pb.1 = 0
    · have hb : pb.2 = false := hpb.2.1 h0
      have hstep_e : encStep e pb.1 pb.2 = e := by simp [encStep, h0]
      have hend_eq : encodeAll e (pb :: rest) = encodeAll e rest := by simp [encodeAll, hstep_e]
      rw [hstep_e] at hf1 heff1 hlo1 hhi1 hft hefft hlot hhit hdec
      rw [hend_eq]
      refine ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, ?_⟩
      simp [decodeAll, decStep, h0, hb, hdec]
    · by_cases hq : pb.1 = QUARTER
      · have hb : pb.2 = true := hpb.2.2 hq
        have hstep_e : encStep e pb.1 pb.2 = e := by simp [encStep, hq]
        have hend_eq : encodeAll e (pb :: rest) = encodeAll e rest := by simp [encodeAll, hstep_e]
        rw [hstep_e] at hf1 heff1 hlo1 hhi1 hft hefft hlot hhit hdec
        rw [hend_eq]
        refine ⟨t1, e1, t', e', hf1, heff1, hlo1, hhi1, hft, hefft, hlot, hhit, ?_⟩
        simp [decodeAll, decStep, hq, hb, hdec]
      · have hp0 : 1 ≤ pb.1 := by omega
        have hp1 : pb.1 < QUARTER := by have := hpb.1; omega
        have hv := narrow_valid hinv hp0 hp1 pb.2
        have hstep_e : encStep e pb.1 pb.2 =
            ⟨(renormEnc (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
                        e.pending e.emitted 32).1,
             (renormEnc (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
                        e.pending e.emitted 32).2.1,
             (renormEnc (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
                        e.pending e.emitted 32).2.2.1,
             (renormEnc (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
                        e.pending e.emitted 32).2.2.2⟩ := by
          simp [encStep, h0, hq]
        let r := renormEnc (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
                           e.pending e.emitted 32
        have hstep_r : encStep e pb.1 pb.2 = ⟨r.1, r.2.1, r.2.2.1, r.2.2.2⟩ := hstep_e
        rw [hstep_r] at hf1 heff1 hlo1 hhi1 hdec
        obtain ⟨t0, e0, tr1, er1, hf0, heff0, hlo0, hhi0, hfr1, heffr1, _, _, hren⟩ :=
          renorm_roundtrip 32 (narrow e.lo e.hi pb.1 pb.2).1 (narrow e.lo e.hi pb.1 pb.2).2
            e.pending e.emitted full hv.1 hv.2 ⟨t1, e1, hf1, heff1, hlo1, hhi1⟩
        have hteq : tr1 = t1 := List.append_cancel_left (hfr1.symm.trans hf1)
        rw [hteq] at heffr1
        have heq_e : er1 = e1 := effTail_unique heffr1 heff1
        rw [heq_e] at hren
        have ⟨hm0, hm1⟩ := mid_interior hinv hp0 hp1
        have hbounds_and_bit :
            (e.lo ≤ read32 e0 ∧ read32 e0 ≤ e.hi) ∧
            decide (mid e.lo e.hi pb.1 ≤ read32 e0) = pb.2 := by
          cases hb : pb.2
          · simp only [narrow, hb, Bool.false_eq_true, ↓reduceIte] at hlo0 hhi0
            exact ⟨⟨hlo0, by omega⟩, by simp; omega⟩
          · simp only [narrow, hb, ↓reduceIte] at hlo0 hhi0
            exact ⟨⟨by omega, hhi0⟩, by simp; omega⟩
        refine ⟨t0, e0, t', e', hf0, heff0, hbounds_and_bit.1.1, hbounds_and_bit.1.2,
          hft, hefft, hlot, hhit, ?_⟩
        simp only [List.map_cons, decodeAll, decStep, h0, hq, ↓reduceIte]
        rw [hbounds_and_bit.2, hren]
        have hdec_eq : decodeAll ⟨r.1, r.2.1, read32 e1, e1.drop 32⟩ (rest.map Prod.fst) =
            (rest.map Prod.snd, ⟨(encodeAll e (pb :: rest)).lo, (encodeAll e (pb :: rest)).hi,
              read32 e', e'.drop 32⟩) := by
          simpa [encodeAll, hstep_r] using hdec
        rw [hdec_eq]

/-- **Universal round-trip and `check_end` theorem for `core/codec.h`.**
    For every finite valid sequence of `(p, bit)` pairs, encoding with `encodeAll`,
    closing with `finishBits`, zero-padding to a byte boundary, and decoding with
    `decodeAll` recovers the exact original bit sequence and leaves between 2 and 9
    trailing zero bits. -/
theorem roundtrip_exact (seq : List (Nat × Bool)) (hvalid : ∀ pb ∈ seq, ValidPair pb) :
    let enc := encodeAll EncState.init seq
    let padded := padToByte (finishBits enc)
    let (decoded, dEnd) := decodeAll (DecState.init padded) (seq.map Prod.fst)
    decoded = seq.map Prod.snd ∧
    2 ≤ dEnd.rest.length ∧ dEnd.rest.length ≤ 9 ∧
    dEnd.rest.all (fun b => b == false) = true := by
  dsimp only
  let enc := encodeAll EncState.init seq
  let padded := padToByte (finishBits enc)
  have hinv_end : Inv enc.lo enc.hi :=
    encodeAll_preserves_inv seq EncState.init inv_init (fun pb h => (hvalid pb h).1)
  obtain ⟨k, hk, hpad⟩ := padToByte_append_zeros (finishBits enc)
  let bEnd := decide (QUARTER ≤ enc.lo)
  let zeros := List.replicate (32 + k) false
  have hfull : padded = enc.emitted ++ (emit bEnd (enc.pending + 1) ++ zeros) := by
    change padToByte (finishBits enc) = enc.emitted ++ (emit bEnd (enc.pending + 1) ++ zeros)
    rw [hpad, finishBits]
    simp [bEnd, zeros, rep_add, List.append_assoc]
  have heff_end : EffTail enc.pending (emit bEnd (enc.pending + 1) ++ zeros)
      (bEnd :: (!bEnd) :: zeros) := by
    cases hp : enc.pending with
    | zero => simp [EffTail, emit]
    | succ m =>
      refine ⟨bEnd, (!bEnd) :: zeros, ?_, rfl⟩
      simp [emit, rep_succ_append (m + 1) (!bEnd), List.append_assoc]
  have hbounds_end : enc.lo ≤ read32 (bEnd :: (!bEnd) :: zeros) ∧
      read32 (bEnd :: (!bEnd) :: zeros) ≤ enc.hi := by
    rcases hinv_end with ⟨hl, hh, _, _⟩
    have hz : readBitsAux 30 zeros = 0 := by
      have : ∀ n m, readBitsAux n (List.replicate m false) = 0 := by
        intro n
        induction n with
        | zero => intro _; rfl
        | succ n ih =>
          intro m
          cases m with
          | zero => rfl
          | succ m => simp [readBitsAux, List.replicate_succ, ih]
      exact this 30 (32 + k)
    by_cases hq : QUARTER ≤ enc.lo
    · have hb : bEnd = true := by simp [bEnd, hq]
      have hx : read32 (true :: false :: zeros) = HALF := by
        rw [read32_cons_true_false, hz, Nat.add_zero]
      rw [hb, Bool.not_true, hx]
      unfold HALF; omega
    · have hb : bEnd = false := by simp [bEnd, hq]
      have hx : read32 (false :: true :: zeros) = QUARTER := by
        rw [read32_cons_false_true, hz, Nat.add_zero]
      rw [hb, Bool.not_false, hx]
      unfold QUARTER at hq ⊢; omega
  obtain ⟨t0, e0, t', e', hf0, heff0, _, _, hfend, heffend, _, _, hdec⟩ :=
    encodeAll_roundtrip seq EncState.init padded inv_init hvalid
      ⟨emit bEnd (enc.pending + 1) ++ zeros, bEnd :: (!bEnd) :: zeros,
        hfull, heff_end, hbounds_end.1, hbounds_end.2⟩
  have he0 : e0 = padded := by
    have ht0 : t0 = padded := by simpa [EncState.init] using hf0.symm
    exact heff0.trans ht0
  rw [he0] at hdec
  have hteq : t' = emit bEnd (enc.pending + 1) ++ zeros :=
    List.append_cancel_left (hfend.symm.trans hfull)
  rw [hteq] at heffend
  have he'_eq : e' = bEnd :: (!bEnd) :: zeros := effTail_unique heffend heff_end
  rw [he'_eq] at hdec
  change decodeAll (DecState.init padded) (seq.map Prod.fst) = _ at hdec
  rw [hdec]
  dsimp only
  have hrest : (bEnd :: (!bEnd) :: zeros).drop 32 = List.replicate (2 + k) false := by
    change (List.replicate (32 + k) false).drop 30 = List.replicate (2 + k) false
    have hdrop_rep : ∀ m n, (List.replicate (m + n) false).drop m = List.replicate n false := by
      intro m n
      induction m with
      | zero => simp
      | succ m ihm =>
        rw [Nat.succ_add, List.replicate_succ, List.drop_succ_cons, ihm]
    have hsplit : 32 + k = 30 + (2 + k) := by omega
    rw [hsplit, hdrop_rep]
  simp only [hrest, List.length_replicate, List.all_replicate]
  exact ⟨trivial, by omega, by omega, by simp⟩

end MinArc.ArithmeticCoder
