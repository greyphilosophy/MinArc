import Std

namespace QuantEnvelope

-- Width of a normalized inclusive arithmetic interval after E1/E2/E3.
theorem normalized (l h : Nat) (a : l < 2147483648) (b : 2147483648 ≤ h)
    (c : l < 1073741824 ∨ 3221225472 ≤ h) :
    1073741824 ≤ h+1-l := by omega

-- Cut either side. b is the probability numerator of the observed outcome.
theorem splitBound (w b : Nat) (hw : 1073741824 ≤ w) (hb : b ≤ 65536) :
    let m := ((w-1)*b)/65536 + 1
    m * 1073741824 ≤ w * (16384*b+1) ∧
    (w-m) * 1073741824 ≤ w * (16384*(65536-b)+1) := by
  have e := Nat.div_add_mod ((w-1)*b) 65536
  have r := Nat.mod_lt ((w-1)*b) (by decide : 0 < 65536)
  rw [Nat.sub_mul, Nat.one_mul] at e r ⊢
  have t := Nat.mul_le_mul_left w hb
  have u := Nat.mul_le_mul_right b (show 1 ≤ w by omega)
  rw [Nat.one_mul] at u
  simp only [Nat.mul_add, Nat.mul_one, ← Nat.mul_assoc, Nat.mul_sub_left_distrib]
  rw [Nat.mul_right_comm w 16384 b]
  omega

-- A lower log witness for D/d, in units of 1/s bit, with mantissa m/U.
def Witness (D d s U v m : Nat) := d^s * 2^v * m ≤ D^s * U

theorem start (D d U v : Nat) :
    Witness D d 1 U v (D*U/(d*2^v)) := by
  simp only [Witness, Nat.pow_one]
  exact Nat.mul_div_le _ _

theorem digit (D d s U v m next bit : Nat) (u : 0 < U)
    (prev : Witness D d s U v m) (round : next * 2^bit * U ≤ m*m) :
    Witness D d (s+s) U (v+v+bit) next := by
  unfold Witness at *
  apply Nat.le_of_mul_le_mul_right _ u
  rw [Nat.pow_add, Nat.pow_add, Nat.pow_add, Nat.pow_add]
  calc
    _ = (d^s * 2^v) * (d^s * 2^v) * (next * 2^bit * U) := by ac_rfl
    _ ≤ (d^s * 2^v) * (d^s * 2^v) * (m*m) := Nat.mul_le_mul_left _ round
    _ = (d^s * 2^v * m) * (d^s * 2^v * m) := by ac_rfl
    _ ≤ (D^s * U) * (D^s * U) := Nat.mul_le_mul prev prev
    _ = _ := by ac_rfl

theorem charge (D d s U v m w cut : Nat) (u : 0 < U) (hm : U ≤ m)
    (h : Witness D d s U v m) (hd : 0 < D) (split : cut*D ≤ w*d) :
    cut^s * 2^v ≤ w^s := by
  have price : d^s * 2^v ≤ D^s :=
    Nat.le_of_mul_le_mul_right (Nat.le_trans (Nat.mul_le_mul_left _ hm) h) u
  apply Nat.le_of_mul_le_mul_right _ (Nat.pow_pos (n:=s) hd)
  calc
    _ = (cut*D)^s * 2^v := by rw [Nat.mul_pow]; ac_rfl
    _ ≤ (w*d)^s * 2^v := Nat.mul_le_mul_right _ (Nat.pow_le_pow_left split s)
    _ = w^s * (d^s * 2^v) := by rw [Nat.mul_pow, Nat.mul_assoc]
    _ ≤ _ := Nat.mul_le_mul_left _ price

-- Inductive invariant across the whole trace, including pending E3 shifts.
theorem advance (w cut shifts s v total paid : Nat)
    (inv : w^s * 2^total ≤ (2^32)^s * 2^(paid*s))
    (step : cut^s * 2^v ≤ w^s) :
    (cut*2^shifts)^s * 2^(total+v) ≤ (2^32)^s * 2^((paid+shifts)*s) := by
  rw [Nat.add_mul, Nat.pow_add, Nat.pow_add, Nat.mul_pow, Nat.pow_mul]
  calc
    _ = (cut^s * 2^v) * 2^total * (2^shifts)^s := by ac_rfl
    _ ≤ w^s * 2^total * (2^shifts)^s :=
      Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ step)
    _ ≤ _ := by
      rw [Nat.pow_mul 2 shifts s]
      rw [Nat.pow_mul 2 paid s] at inv
      rw [← Nat.mul_assoc]
      exact Nat.mul_le_mul_right _ inv

-- Finish emits the pending bits plus two. The final normalized width
-- absorbs the two-bit slack, so the byte-padded stream covers all charges.
theorem finish (w s total paid bytes : Nat) (hw : 2^30 ≤ w)
    (inv : w^s * 2^total ≤ (2^32)^s * 2^(paid*s))
    (pad : paid+2 ≤ bytes*8) : total ≤ bytes*8*s := by
  have h := Nat.le_trans
    (Nat.mul_le_mul_right _ (Nat.pow_le_pow_left hw s)) inv
  rw [← Nat.pow_mul, ← Nat.pow_mul, ← Nat.pow_add, ← Nat.pow_add] at h
  have e := (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp h
  have p := Nat.mul_le_mul_right s pad
  rw [Nat.add_mul] at p
  omega

-- A zero feature is invariant under every grid choice.
theorem insensitive (low grid : Nat) (w : Int) (small : low < 128) :
    w * Int.ofNat (grid * (low / 128)) = 0 := by
  simp [Nat.div_eq_of_lt small]

-- An arbitrary price t supports the entire discrete gain curve.
-- Each selected cell has one common weight for every decision in that cell.
theorem cell (base best actual t : Nat) (selected : Bool)
    (opt : best ≤ actual) (off : selected = false → actual = base) :
    base ≤ actual + (if selected then t else 0) + (base-best-t) := by
  cases selected <;> simp_all <;> omega

structure Slot where
  base : Nat
  best : Nat
  actual : Nat
  selected : Bool
  opt : best ≤ actual
  off : selected = false → actual = base

theorem support (xs : List Slot) (t : Nat) :
    (xs.map Slot.base).sum ≤ (xs.map Slot.actual).sum +
      (xs.filter Slot.selected).length * t +
      (xs.map (fun x => x.base-x.best-t)).sum := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have h := cell x.base x.best x.actual t x.selected x.opt x.off
    cases e : x.selected <;>
      simp only [List.map_cons, List.sum_cons, List.filter_cons, e, Bool.false_eq_true,
        ↓reduceIte, List.length_cons, Nat.add_mul, Nat.one_mul] at h ⊢ <;> omega

theorem exclude (base excess t k bits overhead incumbent : Nat)
    (dual : base ≤ bits + k*t + excess)
    (limit : incumbent + k*t + excess ≤ base + overhead) :
    incumbent ≤ bits + overhead := by omega

end QuantEnvelope

namespace QuantEnvelope

-- R(n,k) counts k-subsets. The supplied recurrence is the double count of
-- a subset with one marked member. It suffices even for a joint rank code.
theorem rankCapacity (R : Nat → Nat → Nat)
    (zero : ∀ n, R n 0 = 1)
    (step : ∀ n k, (k+1)*R (n+1) (k+1) = (n+1)*R n k)
    (n k d : Nat) (blocks : k * 2^d ≤ n) :
    2^(k*d) ≤ R n k := by
  induction k generalizing n with
  | zero => simp [zero]
  | succ k ih =>
    have pos : 0 < 2^d := Nat.pow_pos (by decide)
    rw [Nat.succ_mul] at blocks
    cases n with
    | zero => omega
    | succ n =>
      have h := ih n (by omega)
      apply Nat.le_of_mul_le_mul_left _ (Nat.succ_pos k)
      rw [step, Nat.succ_mul k d, Nat.pow_add]
      rw [Nat.mul_comm (2^(k*d)), ← Nat.mul_assoc]
      exact Nat.mul_le_mul (by rw [Nat.succ_mul]; omega) h

-- Joint rank of the support and its 15 possible nonzero values.
-- 15^4 ≥ 2^15 gives a conservative 3.75 bits per active weight.
theorem rankBits (k d bits count : Nat)
    (capacity : 2^(k*d) ≤ count) (encoded : count * 15^k ≤ 2^bits) :
    k * (15+4*d) ≤ 4*bits := by
  have h := Nat.pow_le_pow_left
    (Nat.le_trans (Nat.mul_le_mul_right (15^k) capacity) encoded) 4
  rw [Nat.mul_pow, ← Nat.pow_mul, ← Nat.pow_mul, ← Nat.pow_mul] at h
  have q := Nat.pow_le_pow_left (by decide : 2^15 ≤ (15:Nat)^4) k
  rw [← Nat.pow_mul, ← Nat.pow_mul, Nat.mul_comm 4 k] at q
  have c := Nat.le_trans (Nat.mul_le_mul_left _ q) h
  rw [← Nat.pow_add] at c
  have e := (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp c
  rw [Nat.mul_add, Nat.mul_comm k 15, Nat.mul_comm 4 d, ← Nat.mul_assoc]
  omega

-- A single discrete slope supports every k in [lo,hi]. Use the worse endpoint.
structure Band where
  lo : Nat
  hi : Nat
  d : Nat
  slope : Nat
  excess : Nat

def Band.valid (b : Band) (n : Nat) : Bool :=
  decide (b.lo ≤ b.hi ∧ b.hi * 2^b.d ≤ n ∧
    b.slope ≤ (15+4*b.d)*4194304 ∧
    b.excess ≤ b.lo*((15+4*b.d)*4194304-b.slope))

theorem noGain (b : Band) (n k base actual rank : Nat) (good : b.valid n = true)
    (lo : b.lo ≤ k) (hi : k ≤ b.hi) (code : k*2^b.d ≤ n → k*(15+4*b.d) ≤ 4*rank)
    (dual : base ≤ actual + k*b.slope + b.excess) :
    base ≤ actual + rank*16777216 := by
  simp only [Band.valid, decide_eq_true_eq] at good
  have coded := code (Nat.le_trans (Nat.mul_le_mul_right _ hi) good.2.1)
  have bound := Nat.le_trans good.2.2.2
    (Nat.mul_le_mul_right ((15+4*b.d)*4194304-b.slope) lo)
  rw [Nat.mul_sub_left_distrib, ← Nat.mul_assoc] at bound
  have h := Nat.mul_le_mul_left k good.2.2.1
  rw [← Nat.mul_assoc] at h
  omega

end QuantEnvelope

namespace QuantEnvelope

def covers (n : Nat) : Nat → List Band → Bool
  | start, [] => decide (n < start)
  | start, b::bs => decide (b.lo = start) && b.valid n && covers n (b.hi+1) bs

theorem covered (n k : Nat) (xs : List Band) (start : Nat)
    (ok : covers n start xs = true) (lo : start ≤ k) (hi : k ≤ n) :
    ∃ b ∈ xs, b.valid n = true ∧ b.lo ≤ k ∧ k ≤ b.hi := by
  induction xs generalizing start with
  | nil => simp [covers] at ok; omega
  | cons b bs ih =>
    simp only [covers, Bool.and_eq_true, decide_eq_true_eq] at ok
    by_cases inBand : k ≤ b.hi
    · exact ⟨b, by simp, ok.1.2, by omega, inBand⟩
    · obtain ⟨c,hc,h⟩ := ih (b.hi+1) ok.2 (by omega)
      exact ⟨c, List.mem_cons_of_mem _ hc, h⟩

theorem byteFloor (base payload rank weights : Nat)
    (fixed : base = 66512741380145)
    (bound : base ≤ payload*8*16777216 + (weights+rank)*16777216) :
    495559 ≤ payload + (weights+rank+7)/8 := by omega

end QuantEnvelope

namespace QuantEnvelope

-- The exact two branches of each fixed-point logarithm digit.
theorem roundedDigit (U m : Nat) :
    let q := m*m/U
    let bit := if 2*U ≤ q then 1 else 0
    let next := if 2*U ≤ q then q/2 else q
    next * 2^bit * U ≤ m*m := by
  have h := Nat.mul_div_le (m*m) U
  dsimp only
  split
  · rw [Nat.pow_one, Nat.mul_comm _ U]
    apply Nat.le_trans _ h
    exact Nat.mul_le_mul_left _ (by omega)
  · rw [Nat.pow_zero, Nat.mul_one, Nat.mul_comm]
    exact h

-- If the last still-affordable support size is preceded by a tie, the
-- equality case is excluded too. No monotonicity assumption on trained loss.
structure Cut where
  first : Nat
  last : Nat
  d : Nat
  slope : Nat
  excess : Nat

def Cut.valid (c : Cut) (n base budget : Nat) : Bool :=
  decide (c.first ≤ c.last ∧ c.last * 2^c.d ≤ n ∧
    c.slope ≤ (15+4*c.d)*4194304 ∧
    budget + c.excess ≤ base + c.first*((15+4*c.d)*4194304-c.slope))

theorem pruneTail (c : Cut) (n base budget actual rank k : Nat)
    (check : c.valid n base budget = true)
    (lo : c.first ≤ k) (hi : k ≤ c.last)
    (code : k*2^c.d ≤ n → k*(15+4*c.d) ≤ 4*rank)
    (dual : base ≤ actual + k*c.slope + c.excess) :
    budget ≤ actual + rank*16777216 := by
  simp only [Cut.valid, decide_eq_true_eq] at check
  have encoded := code (Nat.le_trans (Nat.mul_le_mul_right _ hi) check.2.1)
  have bound := Nat.le_trans check.2.2.2 (Nat.add_le_add_left
    (Nat.mul_le_mul_right ((15+4*c.d)*4194304-c.slope) lo) base)
  rw [Nat.mul_sub_left_distrib, ← Nat.mul_assoc] at bound
  have h := Nat.mul_le_mul_left k check.2.2.1
  rw [← Nat.mul_assoc] at h
  omega

theorem readerBudget (main table reader : Nat)
    (bound : 495559 ≤ main + table)
    (win : main + table + reader + 42267 + 19102 < 569632) :
    reader ≤ 12703 := by omega

end QuantEnvelope

namespace QuantEnvelope

-- Physical serialization used by the fixed reader. No address or nibble
-- sharing with the arithmetic stream or packed prefix is permitted.
def physical (n k bytes : Nat) : Prop :=
  bytes = (n+1)/2 ∨ bytes = 3*k

theorem tablePrice (n k d bytes : Nat) (h : physical n k bytes)
    (small : n ≤ 131072) (active : 0 < k) (block : k * 2^d ≤ n) :
    k*(15+4*d) ≤ 4*(8*bytes) := by
  have power : d+1 ≤ 2^d := by
    clear block
    induction d with
    | zero => decide
    | succ i ih => rw [Nat.pow_succ]; omega
  have hp := Nat.mul_le_mul_left k power
  rw [Nat.mul_add, Nat.mul_one] at hp
  have low := Nat.mul_le_mul_right (2^d) active
  rw [Nat.one_mul] at low
  have cap : 2^d ≤ 2^17 := by omega
  have lim := (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp cap
  have bill := Nat.mul_le_mul_left k lim
  rw [Nat.mul_add, Nat.mul_comm 4 d, ← Nat.mul_assoc]
  unfold physical at h
  omega

def sourced (bs : List Band) (xs : List Slot) : Prop :=
  ∀ b ∈ bs, (xs.map (fun x => x.base-x.best-b.slope)).sum = b.excess

-- Fixed prefix length and empirical trace summaries are explicit inputs.
-- The table may be chosen by ANY training algorithm, including an oracle.
theorem fixedFloor (n table main base : Nat) (bs : List Band) (xs : List Slot)
    (width : xs.length = n) (small : n ≤ 131072)
    (complete : covers n 1 bs = true) (facts : sourced bs xs)
    (baseline : (xs.map Slot.base).sum = base)
    (stream : (xs.map Slot.actual).sum ≤ main*8*16777216)
    (encoding : physical n (xs.filter Slot.selected).length table) :
    (base+134217727)/134217728 ≤ main + table := by
  let k := (xs.filter Slot.selected).length
  have size : k ≤ n := by rw [← width]; exact List.length_filter_le _ _
  by_cases zero : k = 0
  · have off : ∀ x ∈ xs, x.selected = false := by
      intro x hx
      cases e : x.selected with
      | false => rfl
      | true =>
        have mem : x ∈ xs.filter Slot.selected := List.mem_filter.mpr ⟨hx,e⟩
        have emp : xs.filter Slot.selected = [] := List.eq_nil_of_length_eq_zero zero
        simp [emp] at mem
    have eq : xs.map Slot.actual = xs.map Slot.base :=
      List.map_congr_left (fun x hx => x.off (off x hx))
    rw [eq] at stream
    omega
  · obtain ⟨b,mem,good,lo,hi⟩ := covered n k bs 1 complete (by omega) size
    have h := support xs b.slope
    rw [facts b mem] at h
    have gate := noGain b n k _ _ (8*table) good lo hi
      (tablePrice n k b.d table encoding small (by omega)) h
    omega

-- Price image of the measured zero-table control and all covered tables.
inductive Price (base overhead controlBytes : Nat) : Nat → Prop where
  | control : Price base overhead controlBytes (overhead + controlBytes)
  | correction (n table main : Nat) (bs : List Band) (xs : List Slot)
      (width : xs.length = n) (small : n ≤ 131072)
      (complete : covers n 1 bs = true) (facts : sourced bs xs)
      (baseline : (xs.map Slot.base).sum = base)
      (stream : (xs.map Slot.actual).sum ≤ main*8*16777216)
      (encoding : physical n (xs.filter Slot.selected).length table) :
      Price base overhead controlBytes (overhead + main + table)

theorem minimum (base overhead controlBytes : Nat)
    (tight : controlBytes = (base+134217727)/134217728) :
    Price base overhead controlBytes (overhead + controlBytes) ∧
    ∀ x, Price base overhead controlBytes x → overhead + controlBytes ≤ x := by
  refine ⟨Price.control, ?_⟩
  intro x hx
  cases hx with
  | control => exact Nat.le_refl _
  | correction n t m bs xs w s c f b a e =>
    have := fixedFloor n t m base bs xs w s c f b a e
    omega


theorem suffixMinimum :
    Price 66512741380145 74861 495559 570420 ∧
    ∀ x, Price 66512741380145 74861 495559 x → 570420 ≤ x :=
  minimum 66512741380145 74861 495559 (by decide)

end QuantEnvelope

namespace QuantEnvelope

-- C(n,k+1)*15^(k+1) is obtained by multiplying the previous exact
-- cardinality by 15*(n-k)/(k+1). Mantissa truncation can only lower it.
theorem compressCount (z e factor divisor shift current next : Nat)
    (h : z*2^e ≤ current) (positive : 0 < divisor)
    (advanceCount : current * factor = next * divisor) :
    ((z*factor/divisor)/2^shift)*2^(e+shift) ≤ next := by
  have drop := Nat.mul_div_le (z*factor/divisor) (2^shift)
  have div := Nat.mul_div_le (z*factor) divisor
  apply Nat.le_of_mul_le_mul_right _ positive
  rw [Nat.pow_add, ← advanceCount]
  calc
    _ = (2^shift*(z*factor/divisor/2^shift))*divisor*2^e := by ac_rfl
    _ ≤ (z*factor/divisor)*divisor*2^e :=
      Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ drop)
    _ ≤ z*factor*2^e := Nat.mul_le_mul_right _ (by rw [Nat.mul_comm]; exact div)
    _ = z*2^e*factor := by ac_rfl
    _ ≤ _ := Nat.mul_le_mul_right _ h

end QuantEnvelope

namespace QuantEnvelope

-- Compose the digit rule using exact natural-number divisions. The terminal
-- mantissa check is deliberately explicit in order to reject a bad scale.
def logSteps (U : Nat) : Nat → Nat → Nat → Nat × Nat
  | 0, v, m => (v, m)
  | i+1, v, m =>
    let q := m*m/U
    let bit := if 2*U ≤ q then 1 else 0
    logSteps U i (v+v+bit) (if 2*U ≤ q then q/2 else q)

theorem logSound (D d U i s v m : Nat) (u : 0 < U)
    (h : Witness D d s U v m) :
    Witness D d (s*2^i) U (logSteps U i v m).1 (logSteps U i v m).2 := by
  induction i generalizing s v m with
  | zero => simpa [logSteps] using h
  | succ i ih =>
    have t := digit D d s U v m _ _ u h (roundedDigit U m)
    rw [Nat.pow_succ, Nat.mul_comm (2^i), ← Nat.mul_assoc, Nat.mul_two]
    exact ih _ _ _ t

theorem logCharge (D d U initial w cut steps : Nat) (u : 0 < U)
    (hd : 0 < D) (split : cut*D ≤ w*d)
    (checked : U ≤ (logSteps U steps initial (D*U/(d*2^initial))).2) :
    cut^(1*2^steps) * 2^(logSteps U steps initial (D*U/(d*2^initial))).1 ≤
    w^(1*2^steps) := by
  have h := logSound D d U steps 1 initial _ u (start D d U initial)
  exact charge D d (1*2^steps) U _ _ w cut u checked h hd split

-- An arithmetic transcript lists a split followed by its normalization shifts.
-- The product invariant also covers zero-cost implied observations by omission.
inductive Transcript (s : Nat) : Nat → Nat → Nat → Prop where
  | init : Transcript s (2^32) 0 0
  | step {w total paid cut v shifts : Nat}
      (prev : Transcript s w total paid)
      (split : cut^s * 2^v ≤ w^s) :
      Transcript s (cut * 2^shifts) (total+v) (paid+shifts)

theorem transcriptBound (s w total paid bytes : Nat)
    (trace : Transcript s w total paid) (hw : 2^30 ≤ w)
    (pad : paid+2 ≤ bytes*8) : total ≤ bytes*8*s := by
  apply finish w s total paid bytes hw _ pad
  clear hw pad
  induction trace with
  | init => simp
  | step prev split ih => exact advance _ _ _ _ _ _ _ ih split

end QuantEnvelope

namespace QuantEnvelope

-- Include an already verified original image. New readers need not attain
-- their lower bounds to rule them out. This version also permits a loose
-- main-stream bound on the challenger.
theorem extendMinimum (original : Nat) (candidate : Nat → Prop)
    (excluded : ∀ x, candidate x → original ≤ x) :
    let legal := fun x => x = original ∨ candidate x
    legal original ∧ ∀ x, legal x → original ≤ x := by
  dsimp only
  refine ⟨Or.inl rfl, ?_⟩
  intro x h
  rcases h with e | c
  · omega
  · exact excluded x c

theorem challenge (base overhead original : Nat)
    (limit : original ≤ overhead + (base+134217727)/134217728)
    (n table main : Nat) (bs : List Band) (xs : List Slot)
    (width : xs.length = n) (small : n ≤ 131072)
    (complete : covers n 1 bs = true) (facts : sourced bs xs)
    (baseline : (xs.map Slot.base).sum = base)
    (stream : (xs.map Slot.actual).sum ≤ main*8*16777216)
    (encoding : physical n (xs.filter Slot.selected).length table) :
    original ≤ overhead + main + table := by
  have := fixedFloor n table main base bs xs width small complete facts baseline stream encoding
  omega

end QuantEnvelope

namespace QuantEnvelope

-- A measured original is always available. Every new table uses one
-- of the checked band lists and one of the two physical encodings.
def Alternatives (families : List (Nat × List Band)) (base overhead total : Nat) : Prop :=
  ∃ n bs table main xs, (n,bs) ∈ families ∧
    (xs : List Slot).length = n ∧ sourced bs xs ∧
    (xs.map Slot.base).sum = base ∧
    (xs.map Slot.actual).sum ≤ main*8*16777216 ∧
    physical n (xs.filter Slot.selected).length table ∧
    total = overhead + main + table

theorem portfolio (families : List (Nat × List Band)) (base overhead original : Nat)
    (all : ∀ entry ∈ families, entry.1 ≤ 131072 ∧ covers entry.1 1 entry.2 = true)
    (bound : original ≤ overhead + (base+134217727)/134217728) :
    let legal := fun x => x = original ∨ Alternatives families base overhead x
    legal original ∧ ∀ x, legal x → original ≤ x := by
  apply extendMinimum
  intro x hx
  obtain ⟨n,bs,t,m,xs,mem,w,f,b,a,e,eq⟩ := hx
  obtain ⟨small,cov⟩ := all _ mem
  rw [eq]
  exact challenge base overhead original bound n t m bs xs w small cov f b a e

end QuantEnvelope

namespace QuantEnvelope

-- The actual sparse reader has a 24-bit entry, even when a hypothetical
-- combinatorial rank would fit in fewer bits. The dense reader pays for
-- every key. These inequalities cover both without charging a rank twice.
structure Summary where
  width : Nat
  totalGain : Nat
  largest : Nat

def Summary.check (s : Summary) : Bool :=
  decide (s.totalGain ≤ ((s.width+1)/2)*134217728 ∧ s.largest ≤ 402653184)

def Summary.matches (s : Summary) (xs : List Slot) : Prop :=
  s.width = xs.length ∧ s.totalGain = (xs.map (fun x => x.base-x.best)).sum ∧
  ∀ x ∈ xs, x.base-x.best ≤ s.largest

theorem physicalFloor (s : Summary) (xs : List Slot) (table main base : Nat)
    (check : s.check = true) (facts : s.matches xs)
    (baseline : (xs.map Slot.base).sum = base)
    (stream : (xs.map Slot.actual).sum ≤ main*8*16777216)
    (encoding : physical s.width (xs.filter Slot.selected).length table) :
    (base+134217727)/134217728 ≤ main+table := by
  simp only [Summary.check, decide_eq_true_eq] at check
  unfold Summary.matches at facts
  rcases encoding with dense | sparse
  · have h := support xs 0
    simp only [Nat.mul_zero, Nat.sub_zero] at h
    omega
  · have h := support xs 402653184
    have empty : (xs.map (fun x => x.base-x.best-402653184)).sum = 0 := by
      have eq : xs.map (fun x => x.base-x.best-402653184) =
          xs.map (fun _ => (0:Nat)) := by
        apply List.map_congr_left
        intro x hx
        have := facts.2.2 x hx
        omega
      rw [eq]
      clear eq h baseline stream facts sparse
      induction xs with
      | nil => rfl
      | cons x xs ih => simp [ih]
    omega

def PhysicalAlternatives (menu : List Summary) (base overhead total : Nat) : Prop :=
  ∃ s ∈ menu, ∃ xs table main, s.matches xs ∧
    (xs.map Slot.base).sum = base ∧
    (xs.map Slot.actual).sum ≤ main*8*16777216 ∧
    physical s.width (xs.filter Slot.selected).length table ∧
    total = overhead + main + table

theorem physicalPortfolio (menu : List Summary) (base overhead original : Nat)
    (all : ∀ s ∈ menu, s.check = true)
    (bound : original ≤ overhead + (base+134217727)/134217728) :
    let legal := fun x => x = original ∨ PhysicalAlternatives menu base overhead x
    legal original ∧ ∀ x, legal x → original ≤ x := by
  apply extendMinimum
  intro x hx
  obtain ⟨s,mem,xs,t,m,f,b,a,e,eq⟩ := hx
  have := physicalFloor s xs t m base (all s mem) f b a e
  omega

end QuantEnvelope

namespace QuantEnvelope

-- Multiplication before division avoids assumptions about rounding in the
-- binomial recurrence. tuples n k = k! * C(n,k) * 15^k.
def tuples (n : Nat) : Nat → Nat
  | 0 => 1
  | k+1 => tuples n k * (n-k) * 15

def factorial : Nat → Nat
  | 0 => 1
  | k+1 => factorial k * (k+1)

structure Point where
  k : Nat
  gain : Nat
  bytes : Nat
  replay : Bool

def Point.check (p : Point) (n base : Nat) : Bool :=
  decide (0 < p.bytes ∧ p.k ≤ n ∧
    factorial p.k * 2^(8*(p.bytes-1)) < tuples n p.k ∧
    (p.replay = true ∨
     (base+134217727)/134217728 ≤ (base-p.gain+134217727)/134217728 + p.bytes))

-- An exceptional point requires exact replay only when the lower charge
-- still fits. For every other assignment the stream bound is sufficient.
def Point.matches (p : Point) (base actual main : Nat) : Prop :=
  base ≤ actual + p.gain ∧
  (p.replay = true → (actual+134217727)/134217728 + p.bytes <
    (base+134217727)/134217728 → (base+134217727)/134217728 ≤ main+p.bytes)

theorem pointBound (p : Point) (base n actual main rank : Nat)
    (ok : p.check n base = true)
    (capacity : tuples n p.k ≤ factorial p.k * 2^(8*rank))
    (charge : actual ≤ main*134217728)
    (facts : p.matches base actual main) :
    (base+134217727)/134217728 ≤ main+rank := by
  simp only [Point.check, decide_eq_true_eq] at ok
  have lower : p.bytes ≤ rank := by
    apply Classical.byContradiction
    intro h
    have e := Nat.pow_le_pow_right (by decide : 0 < 2)
      (show 8*rank ≤ 8*(p.bytes-1) by omega)
    have f := Nat.le_trans capacity (Nat.mul_le_mul_left (factorial p.k) e)
    omega
  unfold Point.matches at facts
  rcases ok.2.2.2 with replay | bound
  · have h := facts.2 replay
    by_cases test : (actual+134217727)/134217728 + p.bytes < (base+134217727)/134217728
    · have t := h test
      omega
    · omega
  · omega

inductive Piece where
  | band (b : Band)
  | point (p : Point)

def Piece.lo : Piece → Nat
  | .band b => b.lo
  | .point p => p.k

def Piece.hi : Piece → Nat
  | .band b => b.hi
  | .point p => p.k

def Piece.ok (n base : Nat) : Piece → Bool
  | .band b => b.valid n
  | .point p => p.check n base

def rankCover (n base : Nat) : Nat → List Piece → Bool
  | start, [] => decide (n < start)
  | start, x::xs => decide (x.lo = start) && x.ok n base && rankCover n base (x.hi+1) xs

-- Numeric facts required only for the relevant support size. 'gain' is
-- bounded by support at the kth marginal. All tied survivors must be replayed.
def Piece.facts (n base k actual main rank : Nat) : Piece → Prop
  | .band b => (k*2^b.d ≤ n → k*(15+4*b.d) ≤ 4*(8*rank)) ∧
      base ≤ actual + k*b.slope + b.excess
  | .point p => tuples n p.k ≤ factorial p.k * 2^(8*rank) ∧ p.matches base actual main

theorem rankedFloor (n base k actual main rank start : Nat) (xs : List Piece)
    (h : rankCover n base start xs = true) (lo : start ≤ k) (hi : k ≤ n)
    (charge : actual ≤ main*134217728)
    (data : ∀ x ∈ xs, x.lo ≤ k → k ≤ x.hi → x.facts n base k actual main rank) :
    (base+134217727)/134217728 ≤ main+rank := by
  induction xs generalizing start with
  | nil => simp [rankCover] at h; omega
  | cons x xs ih =>
    simp only [rankCover, Bool.and_eq_true, decide_eq_true_eq] at h
    by_cases hit : k ≤ x.hi
    · have facts := data x (by simp) (by omega) hit
      cases x with
      | point p => exact pointBound p base n actual main rank h.1.2 facts.1 charge facts.2
      | band b =>
        have low : b.lo ≤ k := Nat.le_trans (Nat.le_of_eq h.1.1) lo
        have gate := noGain b n k base actual (8*rank) h.1.2 low hit facts.1 facts.2
        omega
    · exact ih _ h.2 (by omega) (fun p m => data p (List.mem_cons_of_mem _ m))

end QuantEnvelope
